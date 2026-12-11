# 🚀 06. 6-Stage LLMOps CI/CD Quality Gate (`RAGAS ≥ 0.85` + `3×3 Pass^3` + `CC/CD`)

[![Domain](https://img.shields.io/badge/Domain-LLMOps_%26_Evaluation_CI%2FCD-blue.svg)](#)
[![RAGAS](https://img.shields.io/badge/Eval_Gate-RAGAS_Faithfulness_%E2%89%A5_0.85-green.svg)](#)
[![Consistency](https://img.shields.io/badge/Consistency-3x3_Pass%5E3_%3D_100%25-purple.svg)](#)
[![Infrastructure](https://img.shields.io/badge/Deploy-5%25_Canary_%2B_Auto--Rollback-orange.svg)](#)

---

## 🏛️ Architectural Overview

Shipping GenAI changes without deterministic evaluation gates allows subtle prompt edits or model upgrades to pass unit tests while causing severe factual regressions in production.

This reference architecture implements an **Enterprise 6-Stage LLMOps CI/CD Pipeline with Continuous Calibration**:
1. **Stage 1–3 (PR Static, Security & Unit Gates):** `Ruff`, `Mypy`, `Gitleaks`, `Bandit`/OWASP scanning, and `Pytest` coverage gates (`>85%`).
2. **Stage 4A (`RAGAS ≥ 0.85` + `3×3 Pass^3` Consistency Gate):** Benchmarks golden datasets requiring `Faithfulness ≥ 0.85`, `Relevance ≥ 0.85`, `Context Recall ≥ 0.80`, and **3/3 consecutive clean runs** (`run_pass_cubed_gate`) to catch flaky non-deterministic prompts.
3. **Stage 4B (`v1 → v2` Regression Diff Gate):** Compares PR candidate metrics against the live `v1` baseline (`compare_v1_vs_v2_regression`) and returns `exit_code = 1` to block PR merge on any quality regression.
4. **Stage 5–6 (Signed Non-Root Container & 5% Canary Auto-Rollback):** Ships Cosign-signed containers to `5%` canary traffic and triggers automatic rollback (`evaluate_canary_health`) if `error_rate > 1.0%` or `p95 > 1500ms`.
5. **Continuous Calibration (`CC/CD` Failure Flywheel):** Converts every live production failure or operator flag (`promote_failure_to_golden_dataset`) into a permanent golden regression test case so the same defect can never recur.

---

## 📐 System Architecture Diagram

![06 6-Stage LLMOps CI CD Quality Gate with RAGAS and Pass3](../assets/diagrams/06_llmops_pass3_ragas_cicd_gate.png)

---

## 📂 Blueprint Files

* [`ragas_eval_pipeline_blueprint.py`](./ragas_eval_pipeline_blueprint.py): Executable RAGAS engine, `3×3 Pass^3` consistency runner, `v1 → v2` PR regression diff gate (`exit_code = 1` merge block), `5%` canary auto-rollback evaluator, and `CC/CD` failure-to-golden-test flywheel.

### Quick Verification
```bash
python 06_llmops_ragas_eval/ragas_eval_pipeline_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **Quality Thresholds** | `Faithfulness ≥ 0.85`, `Relevance ≥ 0.85`, `Recall ≥ 0.80` | Prevents silent factual degradation across prompt updates |
| **Flakiness Guard** | `3×3 Pass^3` Consistency Gate (`3/3` clean runs) | Eliminates stochastic prompts that pass only occasionally |
| **Merge Protection** | `v1 → v2` Diff Gate (`exit_code = 1` blocks PR) | Objective, auditable zero-regression enforcement in CI |
| **Production Safety** | `5%` Canary + Auto-Rollback (`error_rate > 1%`) | Limits blast radius and restores SLA automatically |
| **Continuous Learning** | `CC/CD` Failure Flywheel (`ProductionFailureEvent`) | Every production miss permanently strengthens the golden suite |
