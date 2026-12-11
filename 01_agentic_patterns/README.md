# 🧠 01. Stateful Multi-Agent StateGraph Architecture

[![Domain](https://img.shields.io/badge/Domain-Multi--Agent_Orchestration-blue.svg)](#)
[![Orchestrator](https://img.shields.io/badge/Engine-LangGraph_StateGraph-green.svg)](#)
[![Persistence](https://img.shields.io/badge/Persistence-SQLite_%2F_PostgreSQL_Checkpointer-orange.svg)](#)
[![Governance](https://img.shields.io/badge/Governance-Loop_Breakers_%26_HITL-purple.svg)](#)

---

## 🏛️ Architectural Overview

In enterprise deployments, naive single-prompt agent loops fail under production SLAs due to context drift, parallel state overwrites, unbounded token loops, and lack of crash recovery.

This architecture implements a **Stateful LangGraph StateGraph Pattern** with:
1. **Strongly-Typed State Reducers (`Annotated[list, operator.add]`):** Append-only fan-in reducers (`merge_parallel_deltas`) ensuring concurrent parallel workers never overwrite sibling updates.
2. **Hard Loop & Spend Breakers:** Enforces hard `max_iterations ≤ 8`, deterministic duplicate `(node, payload)` call detection, and a per-run USD spend cap (`max_cost_usd`).
3. **Durable Crash-Recovery Checkpointing (`SQLiteCheckpointStore`):** Persists serializable state snapshots after every node transition, recovering state across pod crashes in `<50ms`.
4. **Risk Policy Gate & Cryptographic HITL Resume:** Automatically pauses `HIGH`/`CRITICAL` mutations behind cryptographic `auth_req_*` tokens with 1-click operator resume (`resume_from_hitl`).
5. **`<10ms` Inline Runtime Evaluation:** Zero-LLM output guard verifying non-empty payload, zero SSN/PII leakage (`OWASP LLM02`), and complete decision lineage before release.

---

## 📐 System Architecture Diagram

![01 Stateful Multi-Agent StateGraph with Durable Checkpointing and HITL](../assets/diagrams/01_stateful_multi_agent_hitl.png)

---

## 📂 Blueprint Files

* [`state_graph_blueprint.py`](./state_graph_blueprint.py): Executable Pydantic V2 state schema, parallel reducer fan-in, loop/spend breakers, durable `SQLiteCheckpointStore`, cryptographic HITL pause/resume, and `<10ms` inline runtime verifier.

### Quick Verification
```bash
python 01_agentic_patterns/state_graph_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **State Immutability** | Pydantic V2 + `Annotated[list, operator.add]` | Prevents race conditions in parallel worker fan-in |
| **Loop & Spend Safety** | `max_iterations ≤ 8`, duplicate-call & USD caps | Eliminates runaway agent loops and token bill spikes |
| **Fault Recovery** | Durable `SQLiteCheckpointStore` (`<50ms` load) | Zero state loss across container restarts or pod crashes |
| **Security Control** | Risk Policy Gate + Cryptographic `auth_req_*` HITL | Enforces separation of duties on `HIGH`/`CRITICAL` mutations |
| **Runtime Guard** | `<10ms` Inline Runtime Eval (`inline_runtime_eval`) | Verifies zero PII leaks and audit lineage before egress |
