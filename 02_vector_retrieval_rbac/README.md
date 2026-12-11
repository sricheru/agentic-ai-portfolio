# 🛡️ 02. Zero-Trust Identity-Aware RBAC / ABAC Hybrid RAG

[![Domain](https://img.shields.io/badge/Domain-Enterprise_Retrieval_%26_Vector_Search-blue.svg)](#)
[![Identity](https://img.shields.io/badge/Identity-Microsoft_Entra_ID_(OAuth2)-0078D4.svg)](#)
[![VectorDB](https://img.shields.io/badge/Vector_Engines-Qdrant_%7C_pgvector_%7C_OpenSearch-red.svg)](#)
[![Algorithm](https://img.shields.io/badge/Search-Hybrid_RRF_%2B_Cross--Encoder-green.svg)](#)

---

## 🏛️ Architectural Overview

Standard Retrieval-Augmented Generation (RAG) pipelines ingest documents indiscriminately and filter permissions *after* vector search—causing both **Top-K starvation** and **Sensitive Information Disclosure (`OWASP LLM02`)** when unauthorized or superseded policies outrank authorized documents.

This reference architecture implements **Zero-Trust Identity-Aware RBAC / ABAC Hybrid RAG**:
1. **Entra ID Claims Extraction (`UserSecurityContext`):** Extracts tenant, department, region, roles, Entra groups, and security clearance from validated OAuth2 JWTs.
2. **OBO Semantic Cache with Instant Role Revocation (`OBOSemanticCache`):** Keys cached answers by exact caller ACL fingerprint and purges a user's entries instantly (`revoke_user_clearance`) on role demotion.
3. **Index-Level Pre-Filtering BEFORE Top-K (`VectorDBFilterBuilder`):** Compiles caller `(tenant, clearance, region, roles/groups)` plus `acl.is_active == True` into native database filters *before* similarity scoring—eliminating both unauthorized leakage and superseded document retrieval.
4. **Hybrid RRF (`k=60`), Cross-Encoder Rerank & Intact Table Expansion:** Fuses dense + sparse BM25 scores, reranks top candidates, and expands parent Markdown tables intact (`expand_parent_tables`) so numeric rows are never split.
5. **`<10ms` Inline Runtime Guard (`inline_runtime_guard`):** Verifies every cited chunk ID is a strict subset of authorized chunks, scrubs PII (`OWASP LLM02`), and fails closed with safe abstention when no authorized evidence exists.

---

## 📐 System Architecture Diagram

![02 Zero-Trust Identity-Aware RBAC and ABAC Hybrid RAG](../assets/diagrams/02_zero_trust_rbac_hybrid_rag.png)

---

## 📂 Blueprint Files

* [`rbac_rag_blueprint.py`](./rbac_rag_blueprint.py): Executable Pydantic V2 models for Entra ID security contexts, OBO cache + instant revocation, pre-Top-K `is_active` ACL filters, Hybrid RRF + Cross-Encoder reranking, intact parent table expansion, and `<10ms` inline citation/PII verification.

### Quick Verification
```bash
python 02_vector_retrieval_rbac/rbac_rag_blueprint.py
```

---

## 📊 Key Architectural Specifications

| Specification | Implementation Standard | Enterprise Benefit |
| :--- | :--- | :--- |
| **Identity Source** | Microsoft Entra ID (Tenant / Dept / Region / Clearance) | Native enterprise SSO & multi-attribute ABAC enforcement |
| **Filter Execution** | Pre-Top-K Index Filter (`ACL + is_active == True`) | Zero unauthorized leakage, zero Top-K starvation, zero stale docs |
| **Cache Governance** | OBO ACL-Keyed Cache + `revoke_user_clearance()` | Instant zero-lag revocation when employee permissions change |
| **Hybrid & Tables** | Reciprocal Rank Fusion (`k=60`) + Intact Parent Tables | Preserves exact keywords and multi-column financial tables |
| **Security Standard** | `OWASP LLM02` Mitigation + `<10ms` Runtime Guard | Strict `cited_ids ⊆ authorized_ids` proof + PII scrubbing |
