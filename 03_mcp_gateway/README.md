# 🔌 03. Centralized Model Context Protocol (MCP) Tool Gateway with Sagas

[![Domain](https://img.shields.io/badge/Domain-Standardized_Tool_Interoperability-blue.svg)](#)
[![Protocol](https://img.shields.io/badge/Protocol-Model_Context_Protocol_(JSON--RPC_2.0)-000000.svg)](#)
[![Resilience](https://img.shields.io/badge/Resilience-Idempotency_%2B_Circuit_Breakers_%2B_Sagas-orange.svg)](#)
[![Security](https://img.shields.io/badge/Security-Read%2FWrite_RBAC_(OWASP_LLM06)-purple.svg)](#)

---

## 🏛️ Architectural Overview

Connecting autonomous agents directly to enterprise REST/SOAP APIs and billing databases creates credential sprawl, retry-driven double-billing, partial write corruption, and unmitigated `OWASP LLM06` (Excessive Agency) risk.

This reference architecture implements a **Centralized MCP Tool Gateway with Compensating Sagas**:
1. **JSON-RPC 2.0 Standardization:** Exposes unified `tools/list` and `tools/call` interfaces adhering to the open Model Context Protocol.
2. **Read vs. Write Split & Schema Validation (`ToolOperationMode`):** Separates read-only queries from state-mutating writes, enforcing role RBAC and strict required-field schema checks before dispatch.
3. **Deterministic `idempotency_key` Deduplication:** Computes deterministic SHA-256 keys for `WRITE` tools so agent retries return the original receipt instead of double-billing or duplicating ERP mutations.
4. **3-State Circuit Breaker (`CLOSED → OPEN → HALF_OPEN`) & Transient-Only Retry:** Retries transient faults (`TransientToolError`) with bounded caps while failing fast when downstream legacy systems degrade.
5. **Compensating Saga Auto-Undo (`execute_saga_workflow`):** Issues `undo_token`s on every write and automatically executes compensating rollbacks in reverse order if a multi-step workflow fails mid-flight.
6. **PII-Redacted Tool Results & 90-Day Decision Lineage:** Scrubs SSNs, cards, and credentials locally before returning payloads and appends immutable `AuditRecord` entries (`retention_days=90`).

---

## 📐 System Architecture Diagram

![03 Centralized Model Context Protocol MCP Tool Gateway with Sagas](../assets/diagrams/03_centralized_mcp_saga_gateway.png)

---

## 📂 Blueprint Files

* [`mcp_gateway_blueprint.py`](./mcp_gateway_blueprint.py): Executable JSON-RPC 2.0 MCP Gateway implementing Read/Write RBAC, schema validation, deterministic write idempotency, 3-state circuit breakers, compensating Saga auto-undo, PII redaction, and 90-day audit lineage.

### Quick Verification
```bash
python 03_mcp_gateway/mcp_gateway_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **Protocol Standard** | Model Context Protocol (JSON-RPC 2.0 / SSE) | Cuts new tool onboarding from weeks to `<30` minutes |
| **Agency Isolation** | `READ` vs. `WRITE` Tool Split + RBAC (`OWASP LLM06`) | Prevents unprivileged agents from executing mutating actions |
| **Write Safety** | Deterministic SHA-256 `idempotency_key` Ledger | Guarantees retries never double-charge or duplicate records |
| **Transaction Integrity** | Compensating Saga `undo_token` Auto-Rollback | Zero partial mutations across multi-system legacy workflows |
| **Compliance Lineage** | Local PII Redaction + 90-Day `AuditRecord` Log | Full enterprise traceability with zero sensitive payload leaks |
