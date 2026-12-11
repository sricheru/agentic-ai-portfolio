# 🏛️ 07. Dual-Process Decision Gateway (System 1 Fast vs. System 2 Reasoning)

This directory contains [`enterprise_jev_gateway_service.py`](./enterprise_jev_gateway_service.py) — a 100% runnable, deterministic FastAPI service demonstrating the **Dual-Process Decision Architecture** ("System 1 vs. System 2" cognitive split).

Instead of relying on slow, expensive, non-deterministic Generative LLMs (System 2) to make operational routing, safety, and exact-math decisions, this gateway executes a high-speed, sub-15ms deterministic decision layer (System 1) to enforce safety, isolate OBO caches, compute exact arithmetic in pure Python (`$0` LLM), and gate enterprise tools.

---

## 📐 System Architecture Diagram

![07 Dual-Process Decision Gateway System 1 Fast vs System 2 Reasoning](../assets/diagrams/07_dual_process_decision_gateway.png)

---

## ✅ How to Run the Automated Test Harness

Everything runs locally with zero external API keys required.

### Method 1: Comprehensive Pytest Suite (Recommended)
[`test_enterprise_jev_gateway_service.py`](./test_enterprise_jev_gateway_service.py) covers **19 enterprise test scenarios** (multi-tier routing, OBO tenant/role cache isolation & instant revocation, pure-Python `$0` math fast-path, PII redaction, automatic failover breaker, prompt injection refusal, crisis escalation, 5-stage ERP idempotency & circuit breaker, calibrated RAG abstention, and tri-state legal compliance).

```bash
cd 07_dual_process_jev_gateway
pip install pytest pydantic fastapi
pytest -v test_enterprise_jev_gateway_service.py
```
Expected result: `19 passed` in under 6 seconds.

### Method 2: Self-Contained Script Execution
Run the built-in 7-scenario production verification harness directly:

```bash
python 07_dual_process_jev_gateway/enterprise_jev_gateway_service.py
```

### **Verified Test Coverage Breakdown**

* **Fast Safety Check (`<14ms` Input Guard — Step 1):** Runs *before* cache lookup or model calls to intercept adversarial injections (`SAFE_REFUSAL`), escalate urgent clinical distress (`CRISIS_ESCALATION`), and scrub sensitive PII (`OWASP LLM02`) locally.
* **OBO-Isolated Semantic Cache (`<5ms`, `$0` — Step 2):** Keys cached responses strictly by `(tenant_id, user_role, normalized_query)` so tenants never share cached answers, paired with instant zero-lag role-revocation cache purge (`revoke_role_cache`).
* **Pure Code / SQL Exact Math Fast-Path (`$0` LLM, `<5ms` — Step 4A):** Routes exact percentage and arithmetic queries (`try_deterministic_math`) straight to safe AST-evaluated Python code with zero LLM hallucination risk.
* **Asymmetric Multi-Tier Routing + Failover Breaker (Steps 4B & 4C):** Routes routine traffic to `API_OR_8B`/`MID_TIER`, escalates low-confidence or complex synthesis upward to `FRONTIER`, and fails over automatically to a secondary region provider during primary outages.
* **5-Stage ERP Tool-Call Gatekeeper & Legal Tri-State Gating:** Enforces Pydantic V2 schema checks, OPA spend caps (`>$50,000` `DENY`, `>$10,000` `ASK_HUMAN`), deterministic idempotency keys, agent circuit breakers, calibrated passage abstention, and `ACT / CONFIRM / HUMAN` legal lanes.

---

## 📄 Companion Whitepaper

* [`Sri_Cherukuri_Enterprise_Jev_Architecture_Master_Whitepaper.pdf`](./Sri_Cherukuri_Enterprise_Jev_Architecture_Master_Whitepaper.pdf) — 8-Page Architecture & Benchmark Whitepaper.
