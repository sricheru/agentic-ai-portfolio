# 💰 04. FinOps Semantic Caching, Cascaded Routing, Failover & OWASP Guardrails

[![Domain](https://img.shields.io/badge/Domain-Cost_Governance_%26_LLMOps-blue.svg)](#)
[![Cache](https://img.shields.io/badge/Caching-Tier--0_OBO_Redis_Semantic_Cache-red.svg)](#)
[![Routing](https://img.shields.io/badge/Routing-Cascaded_Model_Router_%2B_Failover-green.svg)](#)
[![Security](https://img.shields.io/badge/Security-OWASP_LLM01_%2F_LLM02_%2B_Kill_Switch-purple.svg)](#)

---

## 🏛️ Architectural Overview

Uncontrolled enterprise LLM usage causes runaway token costs, unpredictable P99 latency spikes, provider-outage downtime, and compliance exposure from prompt injections and PII egress.

This reference architecture implements **FinOps Governance, OBO Caching, Cascaded Routing & Automatic Failover**:
1. **OWASP Perimeter & Dual Kill Switch (`503`):** Evaluates global/per-tenant `KillSwitchController` (`HTTP 503`), blocks `OWASP LLM01` prompt injections, and detects/redacts `OWASP LLM02` sensitive PII locally before any external model call.
2. **Per-Tenant Rate Limit & Hard Daily Spend Cap (`429`):** `TenantBudgetAndRateGuard` enforces Token-Bucket RPM throttling and strict daily USD spend ceilings (`HTTP 429`).
3. **Tier-0 OBO-Isolated Redis Semantic Cache (`≥ 0.92` Cosine):** Serves semantically equivalent hits in `<15ms` at `$0` API cost while partitioning strictly by `(tenant_id, user_role)` to prevent cross-tenant cache leaks.
4. **Cascaded Complexity Router + Primary→Fallback Failover:** Shifts `60%+` of routine traffic to Tier-1 fast models (`40–60%` blended savings) and automatically fails over (`ResilientModelExecutor`) to a secondary cloud provider during primary model outages.
5. **Structured OTel / Prometheus Cost Telemetry:** Tracks cache hits, USD savings, and failover counts via `GatewayTelemetrySnapshot`.

---

## 📐 System Architecture Diagram

![04 FinOps Semantic Caching Cascaded Routing Failover and OWASP Guardrails](../assets/diagrams/04_finops_caching_failover_guardrails.png)

---

## 📂 Blueprint Files

* [`governance_caching_blueprint.py`](./governance_caching_blueprint.py): Executable Kill Switch (`503`), OWASP `LLM01`/`LLM02` guardrails, per-tenant rate & spend caps (`429`), OBO-isolated semantic cache, cascaded complexity router, automatic primary→fallback failover executor, and FinOps telemetry snapshot.

### Quick Verification
```bash
python 04_cost_and_governance/governance_caching_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **Emergency Stop** | Global & Per-Tenant Kill Switch (`HTTP 503`) | Instant zero-deploy halt during incidents or policy shifts |
| **Budget & Abuse Guard** | Token Bucket RPM + Hard Daily USD Cap (`HTTP 429`) | Eliminates surprise monthly cloud LLM bill overruns |
| **Semantic Cache** | OBO-Isolated `(tenant_id, user_role)` Cosine `≥ 0.92` | `<15ms` latency, `$0` token cost, zero cross-tenant leakage |
| **High Availability** | Cascaded Tier-1/2/3 Routing + Automatic Failover | **40–60% cost reduction** with seamless outage recovery |
| **Safety Governance** | `OWASP LLM01` (Injection) & `OWASP LLM02` (PII) | Blocks adversarial prompts and PII egress at the perimeter |
