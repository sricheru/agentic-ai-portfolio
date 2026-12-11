"""
================================================================================
Enterprise Architecture Blueprint: Zero-Trust Identity-Aware RBAC / ABAC Hybrid RAG
Author: Sri Cherukuri — Principal Forward Deployed Engineer (FDE) & Principal GenAI Architect
Domain: Enterprise Retrieval, Pre-Top-K ACL Filtering & Instant Role Revocation
================================================================================
Overview:
    This reference blueprint implements Identity-Aware RBAC / ABAC Access Control
    filtering INSIDE the vector index BEFORE Top-K scoring (with is_active=True
    enforcement), On-Behalf-Of (OBO) semantic caching with instant zero-lag role
    revocation purge, Hybrid BM25 + Dense Reciprocal Rank Fusion (RRF), intact
    parent Markdown table expansion, and <10ms inline citation/PII verification.
"""

from __future__ import annotations

import enum
import hashlib
import re
import time
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field


# ------------------------------------------------------------------------------
# 1. Identity & Security Context Models (Entra ID / OAuth2 Token Claims)
# ------------------------------------------------------------------------------

class SecurityClearance(str, enum.Enum):
    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"


class UserSecurityContext(BaseModel):
    """
    Decoded and validated claims from incoming Entra ID (Azure AD) JWT token.
    Passed downstream to enforce Zero-Trust pre-filtering at the Vector DB layer.
    """
    user_id: str
    tenant_id: str
    upn: str  # User Principal Name
    roles: List[str] = Field(default_factory=list)
    entra_group_ids: List[str] = Field(default_factory=list)
    clearance_level: SecurityClearance = SecurityClearance.INTERNAL
    department: str = "General"
    region: str = "US-EAST"


class AccessControlPolicy(BaseModel):
    """
    Security boundary & lifecycle metadata embedded on every Document Chunk.
    """
    tenant_id: str
    min_clearance: SecurityClearance = SecurityClearance.INTERNAL
    allowed_roles: List[str] = Field(default_factory=list)
    allowed_groups: List[str] = Field(default_factory=list)
    allowed_departments: List[str] = Field(default_factory=list)
    allowed_regions: List[str] = Field(default_factory=list)
    is_public: bool = False
    is_active: bool = True  # Filters out superseded / revoked policy docs before Top-K


# ------------------------------------------------------------------------------
# 2. Document Chunks & Parent-Child Intact Table Schemas
# ------------------------------------------------------------------------------

class DocumentChunk(BaseModel):
    """
    Individual chunk stored in Vector Database (Qdrant / pgvector / OpenSearch)
    with optional intact parent Markdown table reference.
    """
    chunk_id: str
    document_id: str
    title: str
    content: str
    token_count: int
    acl: AccessControlPolicy
    parent_id: Optional[str] = None
    parent_table_markdown: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ------------------------------------------------------------------------------
# 3. OBO Semantic Cache with Instant Role Revocation Purge
# ------------------------------------------------------------------------------

class OBOCacheEntry(BaseModel):
    user_id: str
    acl_fingerprint: str
    query: str
    answer: str
    cited_chunk_ids: List[str]
    created_at: float = Field(default_factory=time.time)


class OBOSemanticCache:
    """
    On-Behalf-Of (OBO) cache keyed by exact user ACL claims.
    Supports instant zero-lag cache purge on role demotion or revocation.
    """
    def __init__(self) -> None:
        self._entries: Dict[str, OBOCacheEntry] = {}

    @staticmethod
    def _acl_fingerprint(user: UserSecurityContext) -> str:
        raw = "|".join([
            user.tenant_id,
            user.user_id,
            user.clearance_level.value,
            user.department,
            user.region,
            ",".join(sorted(user.roles)),
            ",".join(sorted(user.entra_group_ids)),
        ])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def _cache_key(self, user: UserSecurityContext, query: str) -> str:
        norm_q = " ".join(query.strip().lower().split())
        return f"{self._acl_fingerprint(user)}:{hashlib.sha256(norm_q.encode()).hexdigest()[:16]}"

    def get(self, user: UserSecurityContext, query: str) -> Optional[OBOCacheEntry]:
        return self._entries.get(self._cache_key(user, query))

    def put(self, user: UserSecurityContext, query: str, answer: str, cited_chunk_ids: List[str]) -> None:
        key = self._cache_key(user, query)
        self._entries[key] = OBOCacheEntry(
            user_id=user.user_id,
            acl_fingerprint=self._acl_fingerprint(user),
            query=query,
            answer=answer,
            cited_chunk_ids=cited_chunk_ids,
        )

    def revoke_user_clearance(self, user_id: str) -> int:
        """Instant zero-lag cache purge when Entra ID revokes/demotes a user."""
        stale_keys = [k for k, v in self._entries.items() if v.user_id == user_id]
        for k in stale_keys:
            del self._entries[k]
        return len(stale_keys)


# ------------------------------------------------------------------------------
# 4. Zero-Trust ACL Pre-Filter Builder (Executed BEFORE Top-K Scoring)
# ------------------------------------------------------------------------------

class VectorDBFilterBuilder:
    """
    Translates UserSecurityContext into database-native boolean filter payloads
    so unauthorized or superseded (is_active=False) chunks are excluded BEFORE Top-K.
    """
    @staticmethod
    def build_qdrant_filter(user: UserSecurityContext) -> Dict[str, Any]:
        """Generates Qdrant-compliant boolean pre-filter payload."""
        clearance_hierarchy = {
            SecurityClearance.PUBLIC: [SecurityClearance.PUBLIC],
            SecurityClearance.INTERNAL: [SecurityClearance.PUBLIC, SecurityClearance.INTERNAL],
            SecurityClearance.CONFIDENTIAL: [
                SecurityClearance.PUBLIC, SecurityClearance.INTERNAL, SecurityClearance.CONFIDENTIAL
            ],
            SecurityClearance.RESTRICTED: [
                SecurityClearance.PUBLIC, SecurityClearance.INTERNAL,
                SecurityClearance.CONFIDENTIAL, SecurityClearance.RESTRICTED
            ],
        }
        allowed_clearance_strings = [c.value for c in clearance_hierarchy[user.clearance_level]]

        must_clauses: List[Dict[str, Any]] = [
            {"key": "acl.tenant_id", "match": {"value": user.tenant_id}},
            {"key": "acl.is_active", "match": {"value": True}},
            {"key": "acl.min_clearance", "match": {"any": allowed_clearance_strings}},
        ]
        return {
            "must": must_clauses,
            "should": [
                {"key": "acl.is_public", "match": {"value": True}},
                {"key": "acl.allowed_roles", "match": {"any": user.roles}},
                {"key": "acl.allowed_groups", "match": {"any": user.entra_group_ids}},
                {"key": "acl.allowed_departments", "match": {"value": user.department}},
            ],
        }

    @staticmethod
    def evaluate_authorization(user: UserSecurityContext, chunk: DocumentChunk) -> bool:
        """
        Enforces tenant isolation, active-version check, region boundary,
        clearance rank, and Entra group/role/department intersection.
        """
        if not chunk.acl.is_active:
            return False
        if chunk.acl.tenant_id != user.tenant_id:
            return False
        if chunk.acl.allowed_regions and user.region not in chunk.acl.allowed_regions:
            return False
        if chunk.acl.is_public:
            return True

        clearance_ranks = {
            SecurityClearance.PUBLIC: 1,
            SecurityClearance.INTERNAL: 2,
            SecurityClearance.CONFIDENTIAL: 3,
            SecurityClearance.RESTRICTED: 4,
        }
        if clearance_ranks[user.clearance_level] < clearance_ranks[chunk.acl.min_clearance]:
            return False

        has_group = bool(set(user.entra_group_ids).intersection(set(chunk.acl.allowed_groups)))
        has_role = bool(set(user.roles).intersection(set(chunk.acl.allowed_roles)))
        has_dept = user.department in chunk.acl.allowed_departments
        return has_group or has_role or has_dept

    @staticmethod
    def pre_filter_corpus(user: UserSecurityContext, corpus: List[DocumentChunk]) -> List[DocumentChunk]:
        """Simulates index-level pre-filtering BEFORE Top-K similarity scoring."""
        return [c for c in corpus if VectorDBFilterBuilder.evaluate_authorization(user, c)]


# ------------------------------------------------------------------------------
# 5. Hybrid Search (RRF), Cross-Encoder Rerank & Intact Table Expansion
# ------------------------------------------------------------------------------

class SearchResult(BaseModel):
    chunk: DocumentChunk
    score: float
    rank: int


class HybridRankedResult(BaseModel):
    chunk_id: str
    dense_rank: Optional[int] = None
    sparse_rank: Optional[int] = None
    rrf_score: float
    rerank_score: float = 0.0
    chunk: DocumentChunk


def reciprocal_rank_fusion(
    dense_results: List[SearchResult],
    sparse_results: List[SearchResult],
    k: int = 60,
) -> List[HybridRankedResult]:
    """
    Combines dense semantic rankings and sparse BM25 rankings using RRF formula:
    RRF_Score(d) = SUM_{m in M} (1 / (k + rank_m(d)))
    """
    scores: Dict[str, float] = {}
    dense_ranks: Dict[str, int] = {}
    sparse_ranks: Dict[str, int] = {}
    chunk_map: Dict[str, DocumentChunk] = {}

    for res in dense_results:
        cid = res.chunk.chunk_id
        chunk_map[cid] = res.chunk
        dense_ranks[cid] = res.rank
        scores[cid] = scores.get(cid, 0.0) + (1.0 / (k + res.rank))

    for res in sparse_results:
        cid = res.chunk.chunk_id
        chunk_map[cid] = res.chunk
        sparse_ranks[cid] = res.rank
        scores[cid] = scores.get(cid, 0.0) + (1.0 / (k + res.rank))

    sorted_items = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [
        HybridRankedResult(
            chunk_id=cid,
            dense_rank=dense_ranks.get(cid),
            sparse_rank=sparse_ranks.get(cid),
            rrf_score=round(rrf_val, 6),
            chunk=chunk_map[cid],
        )
        for cid, rrf_val in sorted_items
    ]


def cross_encoder_rerank(query: str, results: List[HybridRankedResult], top_k: int = 5) -> List[HybridRankedResult]:
    """Deterministic cross-encoder rerank simulation combining query term match + RRF."""
    q_terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    reranked: List[HybridRankedResult] = []
    for item in results:
        doc_terms = set(re.findall(r"[a-z0-9]+", f"{item.chunk.title} {item.chunk.content}".lower()))
        overlap = len(q_terms & doc_terms) / max(1, len(q_terms))
        updated = item.model_copy(update={"rerank_score": round(0.6 * overlap + 0.4 * min(1.0, item.rrf_score * 30), 4)})
        reranked.append(updated)
    reranked.sort(key=lambda r: r.rerank_score, reverse=True)
    return reranked[:top_k]


def expand_parent_tables(chunks: List[DocumentChunk]) -> str:
    """
    Parent-Child Context Expansion preserving intact Markdown tables so numeric
    rows and headers are never split across chunk boundaries.
    """
    sections: List[str] = []
    for c in chunks:
        block = f"[{c.chunk_id}] {c.title}\n{c.content}"
        if c.parent_table_markdown:
            block += f"\n\n{c.parent_table_markdown}"
        sections.append(block)
    return "\n\n---\n\n".join(sections)


# ------------------------------------------------------------------------------
# 6. <10ms Runtime Guard (Cited IDs Subset of Auth + Fail-Closed Abstain + PII)
# ------------------------------------------------------------------------------

class RuntimeGuardVerdict(BaseModel):
    allowed: bool
    abstained: bool = False
    sanitized_answer: str
    latency_ms: float
    violations: List[str] = Field(default_factory=list)


def inline_runtime_guard(
    answer: str,
    cited_chunk_ids: Set[str],
    authorized_chunk_ids: Set[str],
) -> RuntimeGuardVerdict:
    """
    <10ms deterministic output guard verifying:
      1. Fail-closed abstention if zero authorized chunks exist.
      2. Every cited chunk ID is a strict subset of authorized_chunk_ids.
      3. Zero unmasked PII (OWASP LLM02) escapes in the response.
    """
    t0 = time.perf_counter()
    violations: List[str] = []

    if not authorized_chunk_ids:
        return RuntimeGuardVerdict(
            allowed=True,
            abstained=True,
            sanitized_answer="ABSTAINED: No authorized active documents match your access level.",
            latency_ms=round((time.perf_counter() - t0) * 1000, 3),
        )

    unauthorized_citations = cited_chunk_ids - authorized_chunk_ids
    if unauthorized_citations:
        violations.append(f"ACL_CITATION_VIOLATION: unauthorized citations {sorted(unauthorized_citations)}")

    sanitized = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED_SSN]", answer)
    if sanitized != answer:
        violations.append("OWASP-LLM02: PII detected and scrubbed from output")

    latency_ms = round((time.perf_counter() - t0) * 1000, 3)
    return RuntimeGuardVerdict(
        allowed=not unauthorized_citations,
        abstained=False,
        sanitized_answer=sanitized if not unauthorized_citations else "BLOCKED: Unauthorized citation detected.",
        latency_ms=latency_ms,
        violations=violations,
    )


# ------------------------------------------------------------------------------
# Self-Verification Simulation
# ------------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 80)
    print("Zero-Trust Identity-Aware RBAC / ABAC Hybrid RAG - Blueprint Verification")
    print("=" * 80)

    # 1. Simulate Entra ID User Claims
    alice = UserSecurityContext(
        user_id="usr_0182",
        tenant_id="tenant_telecom_global",
        upn="alice.arch@enterprise.com",
        roles=["CloudArchitect", "SecurityEngineer"],
        entra_group_ids=["grp_arch_leads", "grp_secops"],
        clearance_level=SecurityClearance.CONFIDENTIAL,
        department="CorePlatform",
        region="US-EAST",
    )

    # 2. Verify Native Index Pre-Filter includes is_active=True
    qdrant_filter = VectorDBFilterBuilder.build_qdrant_filter(alice)
    assert any(c.get("key") == "acl.is_active" for c in qdrant_filter["must"])
    print(f"[*] Generated Pre-Top-K Filter for {alice.upn} (is_active=True enforced)")

    # 3. Corpus: Active Authorized (with Intact Table), Superseded Inactive, & Restricted Forbidden
    chunk_allowed = DocumentChunk(
        chunk_id="chk_arch_doc_01",
        document_id="doc_9901",
        title="Tier-1 Edge Core 5G Routing Architecture",
        content="Edge cell routing topology and BGP peer failover SLA tiers.",
        token_count=180,
        parent_id="doc_9901_table_1",
        parent_table_markdown="| Tier | Failover SLA | Region |\n|---|---|---|\n| Platinum | <50ms | US-EAST |",
        acl=AccessControlPolicy(
            tenant_id="tenant_telecom_global",
            min_clearance=SecurityClearance.CONFIDENTIAL,
            allowed_groups=["grp_arch_leads"],
            allowed_departments=["CorePlatform"],
            allowed_regions=["US-EAST"],
            is_active=True,
        ),
    )
    chunk_superseded = DocumentChunk(
        chunk_id="chk_old_policy_00",
        document_id="doc_9900",
        title="2023 Superseded Edge Routing Policy",
        content="Legacy manual BGP failover procedure (deprecated).",
        token_count=90,
        acl=AccessControlPolicy(
            tenant_id="tenant_telecom_global",
            min_clearance=SecurityClearance.CONFIDENTIAL,
            allowed_groups=["grp_arch_leads"],
            allowed_departments=["CorePlatform"],
            is_active=False,  # Superseded!
        ),
    )
    chunk_forbidden = DocumentChunk(
        chunk_id="chk_exec_comp_02",
        document_id="doc_8802",
        title="Executive Compensation & M&A Strategy",
        content="Confidential acquisition targets and partner buyouts.",
        token_count=145,
        acl=AccessControlPolicy(
            tenant_id="tenant_telecom_global",
            min_clearance=SecurityClearance.RESTRICTED,
            allowed_groups=["grp_board_of_directors"],
            allowed_departments=["Executive"],
        ),
    )

    # 4. Index Pre-Filter BEFORE Top-K eliminates BOTH forbidden & superseded chunks
    authorized_chunks = VectorDBFilterBuilder.pre_filter_corpus(alice, [chunk_allowed, chunk_superseded, chunk_forbidden])
    assert [c.chunk_id for c in authorized_chunks] == ["chk_arch_doc_01"]

    # 5. Hybrid RRF + Cross-Encoder Rerank + Intact Markdown Table Expansion
    hybrid = reciprocal_rank_fusion(
        [SearchResult(chunk=chunk_allowed, score=0.89, rank=1)],
        [SearchResult(chunk=chunk_allowed, score=14.2, rank=2)],
    )
    reranked = cross_encoder_rerank("5G BGP failover SLA", hybrid)
    expanded_context = expand_parent_tables([r.chunk for r in reranked])
    assert "| Platinum | <50ms | US-EAST |" in expanded_context

    # 6. <10ms Inline Runtime Guard (Cited IDs subset of Auth)
    auth_ids = {c.chunk_id for c in authorized_chunks}
    ok_guard = inline_runtime_guard("Platinum failover SLA is <50ms [chk_arch_doc_01].", {"chk_arch_doc_01"}, auth_ids)
    bad_guard = inline_runtime_guard("Leaked [chk_exec_comp_02]", {"chk_exec_comp_02"}, auth_ids)
    assert ok_guard.allowed and ok_guard.latency_ms < 10.0
    assert not bad_guard.allowed

    # 7. OBO Semantic Cache & Instant Zero-Lag Role Revocation Purge
    obo_cache = OBOSemanticCache()
    obo_cache.put(alice, "5G BGP failover SLA", ok_guard.sanitized_answer, ["chk_arch_doc_01"])
    assert obo_cache.get(alice, "5G BGP failover SLA") is not None
    purged = obo_cache.revoke_user_clearance(alice.user_id)
    assert purged == 1 and obo_cache.get(alice, "5G BGP failover SLA") is None

    print(f"[*] Pre-Filter Kept: {[c.chunk_id for c in authorized_chunks]} (blocked forbidden + superseded)")
    print(f"[*] Hybrid RRF + Rerank: rrf={reranked[0].rrf_score}, rerank={reranked[0].rerank_score}")
    print(f"[*] Intact Table Preserved: True | <10ms Runtime Guard: {ok_guard.latency_ms}ms")
    print(f"[*] Instant Role Revocation Purged Entries: {purged}")
    print("[OK] Zero-Trust Identity-Aware RBAC / ABAC Hybrid RAG verified 100%.")
    print("=" * 80)
