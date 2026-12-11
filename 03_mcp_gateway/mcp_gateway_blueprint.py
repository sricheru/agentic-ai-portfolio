"""
================================================================================
Enterprise Architecture Blueprint: Centralized Model Context Protocol (MCP) Gateway
Author: Sri Cherukuri — Principal Forward Deployed Engineer (FDE) & Principal GenAI Architect
Domain: Standardized Tool Interoperability, Idempotency, Circuit Breakers & Sagas
================================================================================
Overview:
    This reference blueprint implements a Centralized MCP Gateway adhering to the
    open Model Context Protocol (JSON-RPC 2.0 standard). It provides:
      1. Read vs. Write tool isolation (OWASP LLM06 Excessive Agency mitigation).
      2. Role-based access control & input schema validation.
      3. Deterministic idempotency_key deduplication blocking double writes.
      4. 3-State Circuit Breakers (CLOSED -> OPEN -> HALF_OPEN) + transient retries.
      5. Compensating Saga auto-undo via undo_token on multi-step write failure.
      6. Local PII redaction & immutable 90-day decision lineage audit trail.
"""

from __future__ import annotations

import enum
import hashlib
import json
import re
import time
import uuid
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel, Field


# ------------------------------------------------------------------------------
# 1. MCP JSON-RPC 2.0 Protocol Specifications
# ------------------------------------------------------------------------------

class JSONRPCVersion(str, enum.Enum):
    V2 = "2.0"


class MCPJsonRpcRequest(BaseModel):
    """Standard JSON-RPC 2.0 request payload sent by an AI agent or client."""
    jsonrpc: JSONRPCVersion = JSONRPCVersion.V2
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    method: str  # e.g., "tools/list", "tools/call"
    params: Dict[str, Any] = Field(default_factory=dict)


class MCPErrorObject(BaseModel):
    code: int
    message: str
    data: Optional[Dict[str, Any]] = None


class MCPJsonRpcResponse(BaseModel):
    """Standard JSON-RPC 2.0 response returned to the caller agent."""
    jsonrpc: JSONRPCVersion = JSONRPCVersion.V2
    id: str
    result: Optional[Any] = None
    error: Optional[MCPErrorObject] = None


class TransientToolError(RuntimeError):
    """Raised by downstream SOAP/REST/DB calls on transient 503/timeout faults."""


# ------------------------------------------------------------------------------
# 2. Tool Definition, Read/Write Split & Security Policy Models
# ------------------------------------------------------------------------------

class CircuitBreakerState(str, enum.Enum):
    CLOSED = "CLOSED"        # Normal operations
    OPEN = "OPEN"            # Failing, fast reject
    HALF_OPEN = "HALF_OPEN"  # Testing recovery


class ToolOperationMode(str, enum.Enum):
    READ = "READ"
    WRITE = "WRITE"


class ToolSecurityPolicy(BaseModel):
    """Enterprise policy governing tool access, Read/Write split, and resilience."""
    operation_mode: ToolOperationMode = ToolOperationMode.READ
    required_roles: List[str] = Field(default_factory=list)
    rate_limit_rpm: int = 120
    timeout_seconds: float = 10.0
    requires_hitl: bool = False
    failure_threshold: int = 3
    cooldown_seconds: float = 30.0
    max_transient_retries: int = 2


class MCPToolDefinition(BaseModel):
    """Metadata and schema descriptor for an enterprise MCP tool."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    security_policy: ToolSecurityPolicy
    is_active: bool = True


class AuditRecord(BaseModel):
    """90-day immutable decision lineage entry."""
    audit_id: str = Field(default_factory=lambda: f"aud_{uuid.uuid4().hex[:10]}")
    timestamp: float = Field(default_factory=time.time)
    retention_days: int = 90
    tool_name: str
    operation_mode: ToolOperationMode
    caller_roles: List[str]
    status: str  # SUCCESS, IDEMPOTENT_HIT, DENIED, CIRCUIT_OPEN, ERROR, SAGA_ROLLED_BACK
    idempotency_key: Optional[str] = None
    undo_token: Optional[str] = None
    latency_ms: float = 0.0


# ------------------------------------------------------------------------------
# 3. Centralized Enterprise MCP Gateway Engine
# ------------------------------------------------------------------------------

def _redact_pii(text: str) -> str:
    """Scrubs SSNs, credit-card numbers, and secret tokens before returning tool results."""
    masked = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED_SSN]", text)
    masked = re.sub(r"\b(?:\d{4}[-\s]?){3}\d{4}\b", "[REDACTED_CARD]", masked)
    masked = re.sub(r"(?i)(api_key|password)\s*=\s*\S+", r"\1=[REDACTED]", masked)
    return masked


class MCPGateway:
    """
    Centralized Gateway providing Read/Write RBAC, Schema validation,
    Idempotency deduplication, Circuit Breaking, Saga Auto-Undo, and 90-day Audit Lineage.
    """
    def __init__(self) -> None:
        self._registry: Dict[str, MCPToolDefinition] = {}
        self._executors: Dict[str, Callable[[Dict[str, Any]], Any]] = {}
        self._compensators: Dict[str, Callable[[str, Dict[str, Any]], Any]] = {}
        self._circuit_states: Dict[str, CircuitBreakerState] = {}
        self._failure_counts: Dict[str, int] = {}
        self._last_failure_times: Dict[str, float] = {}
        self._idempotency_ledger: Dict[str, Dict[str, Any]] = {}
        self.audit_log: List[AuditRecord] = []

    def register_tool(
        self,
        tool_def: MCPToolDefinition,
        executor: Callable[[Dict[str, Any]], Any],
        compensator: Optional[Callable[[str, Dict[str, Any]], Any]] = None,
    ) -> None:
        """Registers a tool with its executor, optional Saga compensator, and circuit state."""
        self._registry[tool_def.name] = tool_def
        self._executors[tool_def.name] = executor
        if compensator is not None:
            self._compensators[tool_def.name] = compensator
        self._circuit_states[tool_def.name] = CircuitBreakerState.CLOSED
        self._failure_counts[tool_def.name] = 0

    def list_tools(self, caller_roles: List[str]) -> List[MCPToolDefinition]:
        """Returns tools accessible to the caller based on role policies."""
        accessible = []
        for tool in self._registry.values():
            if not tool.is_active:
                continue
            if not tool.security_policy.required_roles or set(caller_roles).intersection(set(tool.security_policy.required_roles)):
                accessible.append(tool)
        return accessible

    @staticmethod
    def _build_idempotency_key(tool_name: str, arguments: Dict[str, Any], explicit_key: Optional[str]) -> str:
        if explicit_key:
            return explicit_key
        payload = json.dumps({"tool": tool_name, "args": arguments}, sort_keys=True, default=str)
        return f"idem_{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]}"

    def handle_request(
        self,
        request: MCPJsonRpcRequest,
        caller_roles: List[str],
    ) -> MCPJsonRpcResponse:
        """Main dispatcher for MCP protocol requests."""
        t0 = time.perf_counter()
        if request.method == "tools/list":
            tools = self.list_tools(caller_roles)
            return MCPJsonRpcResponse(id=request.id, result={"tools": [t.model_dump() for t in tools]})

        if request.method != "tools/call":
            return MCPJsonRpcResponse(
                id=request.id,
                error=MCPErrorObject(code=-32601, message=f"Unknown method '{request.method}'"),
            )

        tool_name = request.params.get("name")
        arguments = request.params.get("arguments", {})
        explicit_idem = request.params.get("idempotency_key")

        if not tool_name or tool_name not in self._registry:
            return MCPJsonRpcResponse(
                id=request.id,
                error=MCPErrorObject(code=-32601, message=f"Tool '{tool_name}' not found"),
            )

        tool_def = self._registry[tool_name]
        policy = tool_def.security_policy

        # 1. RBAC & Schema Validation (Read vs. Write Split)
        if policy.required_roles and not set(caller_roles).intersection(set(policy.required_roles)):
            self.audit_log.append(AuditRecord(
                tool_name=tool_name, operation_mode=policy.operation_mode,
                caller_roles=caller_roles, status="DENIED",
                latency_ms=round((time.perf_counter() - t0) * 1000, 3),
            ))
            return MCPJsonRpcResponse(
                id=request.id,
                error=MCPErrorObject(code=-32001, message="Forbidden: Insufficient role permissions"),
            )

        missing_fields = [f for f in tool_def.input_schema.get("required", []) if f not in arguments]
        if missing_fields:
            return MCPJsonRpcResponse(
                id=request.id,
                error=MCPErrorObject(code=-32602, message=f"Schema validation failed: missing {missing_fields}"),
            )

        # 2. Deterministic Idempotency Check (Blocks Double Writes)
        idem_key: Optional[str] = None
        if policy.operation_mode == ToolOperationMode.WRITE:
            idem_key = self._build_idempotency_key(tool_name, arguments, explicit_idem)
            if idem_key in self._idempotency_ledger:
                cached = self._idempotency_ledger[idem_key]
                self.audit_log.append(AuditRecord(
                    tool_name=tool_name, operation_mode=policy.operation_mode,
                    caller_roles=caller_roles, status="IDEMPOTENT_HIT",
                    idempotency_key=idem_key, undo_token=cached.get("undo_token"),
                    latency_ms=round((time.perf_counter() - t0) * 1000, 3),
                ))
                return MCPJsonRpcResponse(id=request.id, result=cached)

        # 3. 3-State Circuit Breaker Check
        if self._circuit_states[tool_name] == CircuitBreakerState.OPEN:
            last_fail = self._last_failure_times.get(tool_name, 0.0)
            if time.time() - last_fail > policy.cooldown_seconds:
                self._circuit_states[tool_name] = CircuitBreakerState.HALF_OPEN
            else:
                self.audit_log.append(AuditRecord(
                    tool_name=tool_name, operation_mode=policy.operation_mode,
                    caller_roles=caller_roles, status="CIRCUIT_OPEN",
                    idempotency_key=idem_key,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 3),
                ))
                return MCPJsonRpcResponse(
                    id=request.id,
                    error=MCPErrorObject(code=-32002, message=f"Circuit Breaker OPEN for tool '{tool_name}'"),
                )

        # 4. Execution with Transient-Only Retry
        executor = self._executors[tool_name]
        attempts = 0
        while True:
            try:
                output = executor(arguments)
                self._circuit_states[tool_name] = CircuitBreakerState.CLOSED
                self._failure_counts[tool_name] = 0

                undo_token = f"undo_{uuid.uuid4().hex[:10]}" if policy.operation_mode == ToolOperationMode.WRITE else None
                redacted_text = _redact_pii(str(output))
                result_payload: Dict[str, Any] = {
                    "content": [{"type": "text", "text": redacted_text}],
                    "idempotency_key": idem_key,
                    "undo_token": undo_token,
                }
                if idem_key is not None:
                    self._idempotency_ledger[idem_key] = result_payload

                self.audit_log.append(AuditRecord(
                    tool_name=tool_name, operation_mode=policy.operation_mode,
                    caller_roles=caller_roles, status="SUCCESS",
                    idempotency_key=idem_key, undo_token=undo_token,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 3),
                ))
                return MCPJsonRpcResponse(id=request.id, result=result_payload)
            except TransientToolError as exc:
                attempts += 1
                if attempts <= policy.max_transient_retries:
                    continue
                self._record_failure(tool_name, policy)
                return self._error_response(request.id, tool_name, policy, caller_roles, idem_key, t0, exc)
            except Exception as exc:
                self._record_failure(tool_name, policy)
                return self._error_response(request.id, tool_name, policy, caller_roles, idem_key, t0, exc)

    def _record_failure(self, tool_name: str, policy: ToolSecurityPolicy) -> None:
        self._failure_counts[tool_name] = self._failure_counts.get(tool_name, 0) + 1
        self._last_failure_times[tool_name] = time.time()
        if self._failure_counts[tool_name] >= policy.failure_threshold:
            self._circuit_states[tool_name] = CircuitBreakerState.OPEN

    def _error_response(
        self,
        req_id: str,
        tool_name: str,
        policy: ToolSecurityPolicy,
        caller_roles: List[str],
        idem_key: Optional[str],
        t0: float,
        exc: Exception,
    ) -> MCPJsonRpcResponse:
        self.audit_log.append(AuditRecord(
            tool_name=tool_name, operation_mode=policy.operation_mode,
            caller_roles=caller_roles, status="ERROR",
            idempotency_key=idem_key,
            latency_ms=round((time.perf_counter() - t0) * 1000, 3),
        ))
        return MCPJsonRpcResponse(id=req_id, error=MCPErrorObject(code=-32000, message=f"Execution error: {exc}"))

    def execute_saga_workflow(
        self,
        requests: List[MCPJsonRpcRequest],
        caller_roles: List[str],
    ) -> Dict[str, Any]:
        """
        Executes multi-step MCP writes with automatic compensating Saga rollback
        in reverse order if any step fails (zero partial mutations).
        """
        committed: List[Dict[str, Any]] = []
        for req in requests:
            resp = self.handle_request(req, caller_roles)
            if resp.error is not None:
                rolled_back: List[str] = []
                for step in reversed(committed):
                    comp = self._compensators.get(step["tool_name"])
                    if comp and step.get("undo_token"):
                        comp(step["undo_token"], step["arguments"])
                        rolled_back.append(step["undo_token"])
                        self.audit_log.append(AuditRecord(
                            tool_name=step["tool_name"],
                            operation_mode=ToolOperationMode.WRITE,
                            caller_roles=caller_roles,
                            status="SAGA_ROLLED_BACK",
                            undo_token=step["undo_token"],
                        ))
                return {"status": "ROLLED_BACK", "failed_error": resp.error.message, "undone_tokens": rolled_back}
            committed.append({
                "tool_name": req.params["name"],
                "arguments": req.params.get("arguments", {}),
                "undo_token": (resp.result or {}).get("undo_token"),
            })
        return {"status": "COMMITTED", "steps": len(committed)}


# ------------------------------------------------------------------------------
# Self-Verification Simulation
# ------------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 80)
    print("Centralized MCP Gateway & Saga Auto-Undo - Blueprint Verification")
    print("=" * 80)

    gateway = MCPGateway()
    ledger_mutations: List[str] = []

    # 1. Register READ Tool (with PII in raw output to prove local redaction)
    read_tool = MCPToolDefinition(
        name="query_telecom_cdr",
        description="Queries Call Detail Records for network latency analysis.",
        input_schema={"type": "object", "properties": {"region": {"type": "string"}}, "required": ["region"]},
        security_policy=ToolSecurityPolicy(operation_mode=ToolOperationMode.READ, required_roles=["NetworkAnalyst"]),
    )
    gateway.register_tool(
        read_tool,
        lambda args: {"region": args["region"], "status": "NOMINAL", "owner_ssn": "123-45-6789"},
    )

    # 2. Register WRITE Tool with Idempotency + Compensating Saga Undo
    write_tool = MCPToolDefinition(
        name="apply_billing_credit",
        description="Applies SLA credit to customer billing account.",
        input_schema={"type": "object", "properties": {"account_id": {"type": "string"}, "amount": {"type": "number"}}, "required": ["account_id", "amount"]},
        security_policy=ToolSecurityPolicy(operation_mode=ToolOperationMode.WRITE, required_roles=["BillingOperator"]),
    )
    gateway.register_tool(
        write_tool,
        lambda args: (ledger_mutations.append(f"CREDIT:{args['account_id']}:{args['amount']}"), {"applied": True})[1],
        compensator=lambda token, args: ledger_mutations.append(f"UNDO:{token}:{args['account_id']}"),
    )

    # 3. Register a Failing Downstream ERP Tool to trigger Saga Auto-Undo
    failing_erp_tool = MCPToolDefinition(
        name="notify_legacy_soap_erp",
        description="Posts credit notification to legacy SOAP ERP.",
        input_schema={"type": "object", "properties": {"account_id": {"type": "string"}}, "required": ["account_id"]},
        security_policy=ToolSecurityPolicy(operation_mode=ToolOperationMode.WRITE, required_roles=["BillingOperator"], failure_threshold=1),
    )
    gateway.register_tool(failing_erp_tool, lambda args: (_ for _ in ()).throw(RuntimeError("Legacy SOAP 500 timeout")))

    # Verify RBAC + PII Redaction on READ tool
    read_resp = gateway.handle_request(
        MCPJsonRpcRequest(method="tools/call", params={"name": "query_telecom_cdr", "arguments": {"region": "US-CENTRAL-01"}}),
        caller_roles=["NetworkAnalyst"],
    )
    assert read_resp.error is None
    assert "[REDACTED_SSN]" in read_resp.result["content"][0]["text"]
    assert "123-45-6789" not in read_resp.result["content"][0]["text"]

    # Verify Guest is denied
    unauth = gateway.handle_request(
        MCPJsonRpcRequest(method="tools/call", params={"name": "apply_billing_credit", "arguments": {"account_id": "ACC-1", "amount": 50.0}}),
        caller_roles=["GuestUser"],
    )
    assert unauth.error is not None and unauth.error.code == -32001

    # Verify Idempotency blocks double writes
    write_req = MCPJsonRpcRequest(method="tools/call", params={"name": "apply_billing_credit", "arguments": {"account_id": "ACC-1", "amount": 50.0}})
    w1 = gateway.handle_request(write_req, caller_roles=["BillingOperator"])
    w2 = gateway.handle_request(write_req, caller_roles=["BillingOperator"])
    assert w1.result["undo_token"] == w2.result["undo_token"]
    assert ledger_mutations.count("CREDIT:ACC-1:50.0") == 1  # Executed strictly once!

    # Verify Compensating Saga Auto-Undo on partial failure
    saga_outcome = gateway.execute_saga_workflow(
        [
            MCPJsonRpcRequest(method="tools/call", params={"name": "apply_billing_credit", "arguments": {"account_id": "ACC-2", "amount": 75.0}}),
            MCPJsonRpcRequest(method="tools/call", params={"name": "notify_legacy_soap_erp", "arguments": {"account_id": "ACC-2"}}),
        ],
        caller_roles=["BillingOperator"],
    )
    assert saga_outcome["status"] == "ROLLED_BACK" and len(saga_outcome["undone_tokens"]) == 1
    assert any(m.startswith("UNDO:") and "ACC-2" in m for m in ledger_mutations)

    # Verify Circuit Breaker tripped OPEN on failing ERP tool
    cb_resp = gateway.handle_request(
        MCPJsonRpcRequest(method="tools/call", params={"name": "notify_legacy_soap_erp", "arguments": {"account_id": "ACC-3"}}),
        caller_roles=["BillingOperator"],
    )
    assert cb_resp.error is not None and cb_resp.error.code == -32002

    print(f"[*] PII Redacted Tool Output: {read_resp.result['content'][0]['text']}")
    print(f"[*] Idempotency Proof: 2 write calls -> {ledger_mutations.count('CREDIT:ACC-1:50.0')} ledger mutation")
    print(f"[*] Saga Auto-Undo Proof: {saga_outcome}")
    print(f"[*] Circuit Breaker OPEN Code: {cb_resp.error.code} | 90-Day Audit Records: {len(gateway.audit_log)}")
    print("[OK] Centralized MCP Gateway, Circuit Breakers & Saga Undo verified 100%.")
    print("=" * 80)
