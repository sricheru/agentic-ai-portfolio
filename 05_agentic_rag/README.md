# 🤖 05. Adaptive Agentic RAG (CRAG + Self-RAG + Fail-Closed Abstention)

[![Domain](https://img.shields.io/badge/Domain-Agentic_RAG_%26_Self--Correction-blue.svg)](#)
[![Pattern](https://img.shields.io/badge/Pattern-CRAG_%2B_Self--RAG_%2B_Fail--Closed-green.svg)](#)
[![Security](https://img.shields.io/badge/Defense-Untrusted_Context_Sandbox-orange.svg)](#)
[![Verification](https://img.shields.io/badge/Eval-%3C10ms_Inline_Citation_%26_Math_Proof-purple.svg)](#)

---

## 🏛️ Architectural Overview

Passive RAG pipelines blindly inject irrelevant or prompt-injected chunks into the LLM window and hallucinate confident-sounding guesses whenever evidence is missing.

This reference architecture implements **Adaptive Agentic RAG with Fail-Closed Safety**:
1. **Corrective RAG Document Grading (`RetrievalGrader`):** Grades each retrieved chunk (`RELEVANT` / `IRRELEVANT` / `AMBIGUOUS`) and discards noisy context before synthesis.
2. **Bounded Query Rewriting (`max_rewrites ≤ 2`):** Decomposes and rewrites queries on context gaps with a strict hard cap of 2 rewrites to prevent infinite retrieval loops.
3. **Fail-Closed Safe Abstention Gate:** When rewrites are exhausted with zero relevant verified chunks, the controller **halts and abstains explicitly** (`abstained=True`) instead of guessing.
4. **`<untrusted_context>` XML Sandboxing (`sandbox_untrusted_context`):** Isolates retrieved documents inside `<untrusted_context>` boundaries and strips indirect prompt-injection directives embedded in external files.
5. **Self-RAG Grounding + `<10ms` Inline Runtime Evaluator:** Validates claims against source chunks (`HallucinationEvaluator`) and executes a `<10ms` deterministic citation-subset and numeric-consistency proof (`InlineRuntimeEvaluator`) before output release.

---

## 📐 System Architecture Diagram

![05 Adaptive Agentic RAG CRAG Self-RAG and Fail-Closed Abstention](../assets/diagrams/05_adaptive_agentic_rag_abstain.png)

---

## 📂 Blueprint Files

* [`agentic_rag_blueprint.py`](./agentic_rag_blueprint.py): Executable Pydantic V2 state graph implementing CRAG grading, bounded query rewriting (`≤ 2`), fail-closed abstention, `<untrusted_context>` indirect-injection sandboxing, Self-RAG verification, and `<10ms` inline citation/math verification.

### Quick Verification
```bash
python 05_agentic_rag/agentic_rag_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **Chunk Filtering** | Corrective RAG (`RetrievalGrader`) | Strips noisy chunks prior to LLM token spend |
| **Loop Protection** | Bounded `max_rewrites ≤ 2` | Eliminates runaway rewrite cycles |
| **Zero-Guess Safety** | Fail-Closed Abstention (`abstained=True`) | Refuses safely when verified evidence is absent |
| **Injection Defense** | `<untrusted_context>` XML Sandboxing | Neutralizes indirect prompt injections hidden in documents |
| **Inline Verification** | Self-RAG + `<10ms` Citation & Numeric Proof | Guarantees every citation and number maps to verified sources |
