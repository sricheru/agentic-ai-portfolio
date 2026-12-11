"""Generate 7 crisp, retina-grade numbered system-design PNG diagrams for agentic-ai-portfolio/README.md.
Uses ReportLab vector Drawing -> PDF -> PyMuPDF 220-DPI PNG for razor-sharp typography and zero visual artifacts.
"""

from __future__ import annotations

import io
from pathlib import Path

import fitz  # PyMuPDF
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors

OUT_DIR = Path(__file__).resolve().parent / "diagrams"

NAVY = colors.HexColor("#0f2942")
BLUE = colors.HexColor("#1d4ed8")
BLUE_BG = colors.HexColor("#eff6ff")
TEAL = colors.HexColor("#0f766e")
TEAL_BG = colors.HexColor("#f0fdfa")
AMBER = colors.HexColor("#b45309")
AMBER_BG = colors.HexColor("#fffbeb")
RED = colors.HexColor("#b91c1c")
RED_BG = colors.HexColor("#fef2f2")
PURPLE = colors.HexColor("#6d28d9")
PURPLE_BG = colors.HexColor("#f5f3ff")
GREEN = colors.HexColor("#15803d")
GREEN_BG = colors.HexColor("#f0FDF4")
SLATE = colors.HexColor("#1e293b")
MUTED = colors.HexColor("#475569")
BORDER = colors.HexColor("#cbd5e1")
CANVAS_BG = colors.HexColor("#f8fafc")


def _frame(title: str, subtitle: str, w: float = 740, h: float = 300) -> Drawing:
    d = Drawing(w, h)
    # Outer crisp white card with subtle light frame
    d.add(Rect(0, 0, w, h, rx=10, ry=10, fillColor=CANVAS_BG, strokeColor=BORDER, strokeWidth=1.2))
    d.add(Rect(0, h - 38, w, 38, rx=10, ry=10, fillColor=NAVY, strokeColor=NAVY))
    # Square off bottom corners of header strip cleanly
    d.add(Rect(0, h - 38, w, 10, fillColor=NAVY, strokeColor=NAVY))
    d.add(String(16, h - 18, title, fontName="Helvetica-Bold", fontSize=11.0, fillColor=colors.white))
    d.add(String(16, h - 32, subtitle, fontName="Helvetica", fontSize=8.2, fillColor=colors.HexColor("#cbd5e1")))
    return d


def _box(
    d: Drawing,
    x: float,
    y: float,
    w: float,
    h: float,
    step: str,
    title: str,
    l1: str,
    l2: str,
    stroke: colors.Color,
    fill: colors.Color,
) -> None:
    d.add(Rect(x, y, w, h, rx=8, ry=8, fillColor=fill, strokeColor=stroke, strokeWidth=1.6))
    d.add(Circle(x + 15, y + h - 15, 10, fillColor=stroke, strokeColor=stroke))
    d.add(String(x + 15, y + h - 18.5, step, fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(x + 30, y + h - 18.5, title, fontName="Helvetica-Bold", fontSize=9.4, fillColor=NAVY))
    d.add(String(x + 10, y + h - 37, l1, fontName="Helvetica", fontSize=8.1, fillColor=SLATE))
    if l2:
        d.add(String(x + 10, y + h - 50, l2, fontName="Helvetica", fontSize=7.9, fillColor=MUTED))


def _arrow(
    d: Drawing,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    color: colors.Color = SLATE,
    label_dx: float = 0.0,
    label_dy: float = 0.0,
) -> None:
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.5))
    dx, dy = x2 - x1, y2 - y1
    dist = max((dx * dx + dy * dy) ** 0.5, 1.0)
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux
    tip = [x2, y2, x2 - 7 * ux + 3.5 * px, y2 - 7 * uy + 3.5 * py, x2 - 7 * ux - 3.5 * px, y2 - 7 * uy - 3.5 * py]
    d.add(Polygon(tip, fillColor=color, strokeColor=color))
    if label:
        mx, my = (x1 + x2) / 2 + label_dx, (y1 + y2) / 2 + label_dy
        lw = len(label) * 4.5 + 10
        d.add(Rect(mx - lw / 2, my - 6, lw, 12.5, rx=4, ry=4, fillColor=colors.white, strokeColor=color, strokeWidth=0.6))
        d.add(String(mx, my - 2.6, label, fontName="Helvetica-Bold", fontSize=7.3, fillColor=color, textAnchor="middle"))


def _under_arrow(
    d: Drawing,
    x_start: float,
    y_start: float,
    x_end: float,
    y_end: float,
    y_lane: float = 14.0,
    label: str = "",
    color: colors.Color = SLATE,
) -> None:
    """Clean 90-degree orthogonal route underneath middle boxes — zero line crossings."""
    d.add(Line(x_start, y_start, x_start, y_lane, strokeColor=color, strokeWidth=1.5))
    d.add(Line(x_start, y_lane, x_end, y_lane, strokeColor=color, strokeWidth=1.5))
    _arrow(d, x_end, y_lane, x_end, y_end, label="", color=color)
    if label:
        mx = (x_start + x_end) / 2
        lw = len(label) * 4.5 + 10
        d.add(Rect(mx - lw / 2, y_lane - 6, lw, 12.5, rx=4, ry=4, fillColor=colors.white, strokeColor=color, strokeWidth=0.6))
        d.add(String(mx, y_lane - 2.6, label, fontName="Helvetica-Bold", fontSize=7.3, fillColor=color, textAnchor="middle"))


def _save_png(drawing: Drawing, out_png: Path, dpi: int = 220) -> None:
    pdf_bytes = io.BytesIO()
    renderPDF.drawToFile(drawing, pdf_bytes)
    doc = fitz.open(stream=pdf_bytes.getvalue(), filetype="pdf")
    try:
        pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        pix.save(out_png)
    finally:
        doc.close()


def diag_01_stateful_agent() -> Drawing:
    d = _frame(
        "01 — STATEFUL MULTI-AGENT STATEGRAPH WITH DURABLE CHECKPOINTING & HITL",
        "LangGraph StateGraph  |  Typed Reducers  |  Loop & Spend Breakers  |  Zero-State-Loss Resume",
    )
    _box(d, 18, 158, 152, 72, "1", "Goal & Planner", "Decompose DAG steps", "Idempotent thread_id", BLUE, BLUE_BG)
    _box(d, 198, 158, 162, 72, "2", "Parallel Workers", "Typed State Reducers", "Annotated[list, add]", TEAL, TEAL_BG)
    _box(d, 388, 158, 158, 72, "3", "Loop & $ Breaker", "Hard max_steps <= 8", "Dup-call & budget cap", AMBER, AMBER_BG)
    _box(d, 574, 158, 148, 72, "4", "Risk Policy Gate", "Low risk -> Execute", "High risk -> Pause", RED, RED_BG)

    _box(d, 48, 28, 200, 74, "5A", "Durable Checkpointer", "SQLite / PostgreSQL State", "Survives Pod Crash (<50ms)", PURPLE, PURPLE_BG)
    _box(d, 282, 28, 200, 74, "5B", "HITL Approval Gate", "Cryptographic Token Pause", "1-Click Operator Resume", RED, RED_BG)
    _box(d, 516, 28, 206, 74, "6", "Verified Final Output", "<10ms Inline Runtime Eval", "Full Trace & Audit Log", GREEN, GREEN_BG)

    _arrow(d, 170, 194, 198, 194)
    _arrow(d, 360, 194, 388, 194)
    _arrow(d, 546, 194, 574, 194)
    _arrow(d, 279, 158, 148, 102, "Save Every Node", PURPLE, label_dx=-10, label_dy=4)
    _arrow(d, 648, 158, 415, 102, "High Risk", RED, label_dx=-10, label_dy=6)
    _arrow(d, 675, 158, 675, 102, "Low Risk", GREEN)
    _arrow(d, 482, 65, 516, 65, "Approved", GREEN, label_dy=12)
    return d


def diag_02_rbac_hybrid_rag() -> Drawing:
    d = _frame(
        "02 — ZERO-TRUST IDENTITY-AWARE RBAC / ABAC HYBRID RAG ARCHITECTURE",
        "Microsoft Entra ID  |  Pre-Filter Inside Index BEFORE Top-K  |  Instant Role Revocation  |  Zero ACL Leaks",
    )
    _box(d, 18, 158, 154, 72, "1", "Entra ID Auth", "Validate OAuth2 JWT", "Tenant / Dept / Region", BLUE, BLUE_BG)
    _box(d, 198, 158, 166, 72, "2", "OBO Cache & Revoke", "Keyed by Exact ACLs", "Instant Purge on Demote", RED, RED_BG)
    _box(d, 390, 158, 162, 72, "3", "Index Pre-Filter", "ACL + is_active=True", "BEFORE Top-K Scoring", TEAL, TEAL_BG)
    _box(d, 578, 158, 144, 72, "4", "Hybrid RRF", "BM25 + Dense Vector", "Cross-Encoder Rerank", BLUE, BLUE_BG)

    _box(d, 64, 28, 196, 74, "5", "Intact Table Expansion", "Parent-Child Context", "Preserves Markdown Tables", PURPLE, PURPLE_BG)
    _box(d, 294, 28, 196, 74, "6", "Grounded Synthesis", "Authorized Chunks Only", "Strict Source Citations", TEAL, TEAL_BG)
    _box(d, 524, 28, 198, 74, "7", "<10ms Runtime Guard", "Cited IDs Subset of Auth", "Fail-Closed Abstain + PII", GREEN, GREEN_BG)

    _arrow(d, 172, 194, 198, 194)
    _arrow(d, 364, 194, 390, 194, "Miss", SLATE, label_dy=12)
    _arrow(d, 552, 194, 578, 194)
    _arrow(d, 650, 158, 180, 102, "Authorized Top-K", TEAL, label_dy=4)
    _arrow(d, 260, 65, 294, 65)
    _arrow(d, 490, 65, 524, 65)
    return d


def diag_03_mcp_gateway() -> Drawing:
    d = _frame(
        "03 — CENTRALIZED MODEL CONTEXT PROTOCOL (MCP) TOOL GATEWAY WITH SAGAS",
        "JSON-RPC 2.0 / SSE  |  Read vs. Write Split  |  Idempotency  |  Circuit Breaker  |  Compensating Saga Undo",
    )
    _box(d, 18, 158, 154, 72, "1", "Agent Tool Call", "JSON-RPC tools/call", "Caller OBO Identity", BLUE, BLUE_BG)
    _box(d, 198, 158, 162, 72, "2", "RBAC & Schema", "Validate Role & Args", "Read vs. Write Split", RED, RED_BG)
    _box(d, 386, 158, 162, 72, "3", "Idempotency Check", "Deterministic Key", "Blocks Double Writes", AMBER, AMBER_BG)
    _box(d, 574, 158, 148, 72, "4", "Circuit Breaker", "Closed->Open->Half", "Transient-Only Retry", PURPLE, PURPLE_BG)

    _box(d, 48, 38, 200, 74, "5A", "Enterprise Systems", "CRM / ERP / Billing", "Legacy SOAP / REST / DB", TEAL, TEAL_BG)
    _box(d, 282, 38, 200, 74, "5B", "Saga Auto-Undo", "Compensating undo_token", "Zero Partial Mutations", RED, RED_BG)
    _box(d, 516, 38, 206, 74, "6", "Audited ToolResult", "PII Redacted Payload", "90-Day Decision Lineage", GREEN, GREEN_BG)

    _arrow(d, 172, 194, 198, 194)
    _arrow(d, 360, 194, 386, 194)
    _arrow(d, 548, 194, 574, 194)
    _arrow(d, 648, 158, 180, 112, "Healthy Call", TEAL, label_dy=4)
    _arrow(d, 248, 75, 282, 75, "Fail", RED, label_dy=12)
    _under_arrow(d, 148, 38, 619, 38, y_lane=14, label="Success", color=GREEN)
    return d


def diag_04_cost_governance() -> Drawing:
    d = _frame(
        "04 — FINOPS SEMANTIC CACHING, CASCADED ROUTING, FAILOVER & OWASP GUARDRAILS",
        "40-60% Cost Reduction  |  OWASP LLM01/LLM02  |  Rate Limit & Budget Caps (429)  |  Dual Kill Switch (503)",
    )
    _box(d, 18, 158, 154, 72, "1", "OWASP Perimeter", "Kill Switch (503) Check", "LLM01 Inj + LLM02 PII", RED, RED_BG)
    _box(d, 198, 158, 162, 72, "2", "Rate & $ Guard", "Token Bucket (429)", "Tenant Daily Spend Cap", AMBER, AMBER_BG)
    _box(d, 386, 158, 162, 72, "3", "Tier-0 OBO Cache", "Redis Cosine >= 0.92", "$0 Cost  |  <15ms Hit", GREEN, GREEN_BG)
    _box(d, 574, 158, 148, 72, "4", "Complexity Router", "Low -> Tier-1 Fast", "High -> Tier-2 Flagship", BLUE, BLUE_BG)

    _box(d, 48, 38, 200, 74, "5A", "Tier-1 Fast Models", "60%+ Traffic Routed", "Flash / Mini / Micro", TEAL, TEAL_BG)
    _box(d, 282, 38, 200, 74, "5B", "Tier-2 + Failover", "Sonnet / GPT-4o / Pro", "Auto Fallback on Outage", PURPLE, PURPLE_BG)
    _box(d, 516, 38, 206, 74, "6", "Telemetry & Cache", "Pydantic V2 Validated", "OTel + Prometheus Cost", NAVY, BLUE_BG)

    _arrow(d, 172, 194, 198, 194)
    _arrow(d, 360, 194, 386, 194)
    _arrow(d, 548, 194, 574, 194, "Miss", SLATE, label_dy=12)
    _arrow(d, 618, 158, 160, 112, "Simple", TEAL, label_dx=-35, label_dy=6)
    _arrow(d, 668, 158, 410, 112, "Complex", PURPLE, label_dx=12, label_dy=6)
    _under_arrow(d, 148, 38, 619, 38, y_lane=14, label="Fast Path", color=TEAL)
    _arrow(d, 482, 75, 516, 75)
    return d


def diag_05_agentic_rag() -> Drawing:
    d = _frame(
        "05 — ADAPTIVE AGENTIC RAG (CRAG + SELF-RAG + FAIL-CLOSED ABSTENTION)",
        "Document Grading  |  Query Decomposition Rewrite  |  Hallucination Verifier  |  Safe Abstention",
    )
    _box(d, 18, 158, 154, 72, "1", "Initial Retrieval", "Hybrid Vector + BM25", "Top-K Authorized Docs", BLUE, BLUE_BG)
    _box(d, 198, 158, 162, 72, "2", "Relevance Grader", "CRAG Chunk Scoring", "Filters Noisy Chunks", AMBER, AMBER_BG)
    _box(d, 386, 158, 162, 72, "3", "Query Rewriter", "Bounded Rewrite (<=2)", "Secondary Retrieval", PURPLE, PURPLE_BG)
    _box(d, 574, 158, 148, 72, "4", "Fail-Closed Gate", "No Valid Evidence?", "Safe Abstain (No Guess)", RED, RED_BG)

    _box(d, 64, 28, 196, 74, "5", "Grounded Generator", "Strict Context Sandbox", "<untrusted_context>", TEAL, TEAL_BG)
    _box(d, 294, 28, 196, 74, "6", "Self-RAG Verifier", "Claim-to-Chunk Check", "Detects Unsupported Text", AMBER, AMBER_BG)
    _box(d, 524, 28, 198, 74, "7", "<10ms Inline Eval", "Citation & Math Proof", "Verified Cited Answer", GREEN, GREEN_BG)

    _arrow(d, 172, 194, 198, 194)
    _arrow(d, 360, 194, 386, 194, "Gap", PURPLE, label_dy=12)
    _arrow(d, 548, 194, 574, 194, "Empty", RED, label_dy=12)
    _arrow(d, 279, 158, 162, 102, "Relevant", TEAL)
    _arrow(d, 467, 158, 220, 102, "Found", TEAL, label_dx=15, label_dy=4)
    _arrow(d, 260, 65, 294, 65)
    _arrow(d, 490, 65, 524, 65, "Grounded", GREEN, label_dy=12)
    return d


def diag_06_llmops_cicd() -> Drawing:
    d = _frame(
        "06 — 6-STAGE LLMOPS CI/CD QUALITY GATE (RAGAS >= 0.85 + 3x3 PASS^3 + CC/CD)",
        "GitHub Actions PR Gate  |  v1 vs. v2 Regression Diff  |  Canary Rollout  |  Continuous Failure Flywheel",
    )
    _box(d, 18, 158, 154, 72, "1", "PR & Static Scan", "Ruff + Mypy + Pytest", "Gitleaks + OWASP Scan", BLUE, BLUE_BG)
    _box(d, 198, 158, 166, 72, "2", "3x3 Pass^3 & RAGAS", "Faithfulness >= 0.85", "3/3 Clean Runs Required", AMBER, AMBER_BG)
    _box(d, 390, 158, 162, 72, "3", "v1 -> v2 Diff Gate", "Blocks Any Regression", "Exit 1 Stops PR Merge", RED, RED_BG)
    _box(d, 578, 158, 144, 72, "4", "Signed Container", "Non-Root Dockerfile", "Cosign + Registry Push", TEAL, TEAL_BG)

    _box(d, 48, 28, 200, 74, "5", "5% Canary Rollout", "EKS / Cloud Run / ECS", "Auto Rollback Err > 1%", GREEN, GREEN_BG)
    _box(d, 282, 28, 200, 74, "6", "Live Observability", "Prometheus + OTel Spans", "Langfuse Cost & Drift", BLUE, BLUE_BG)
    _box(d, 516, 28, 206, 74, "7", "CC/CD Flywheel", "Live Fails / User Flags", "-> New Golden Test Case", PURPLE, PURPLE_BG)

    _arrow(d, 172, 194, 198, 194)
    _arrow(d, 364, 194, 390, 194)
    _arrow(d, 552, 194, 578, 194, "Pass", GREEN, label_dy=12)
    _arrow(d, 650, 158, 180, 102, "Deploy", GREEN, label_dy=4)
    _arrow(d, 248, 65, 282, 65)
    _arrow(d, 482, 65, 516, 65)
    return d


def diag_07_dual_process() -> Drawing:
    d = _frame(
        "07 — DUAL-PROCESS DECISION GATEWAY (SYSTEM 1 FAST VS. SYSTEM 2 REASONING)",
        "Sub-15ms Deterministic Triage  |  OBO Cache Isolation  |  Pure Python Math Path  |  Automatic Failover",
    )
    _box(d, 18, 158, 158, 72, "1", "Fast Safety Check", "<14ms Input Guard", "PII, Injection & Crisis", RED, RED_BG)
    _box(d, 202, 158, 160, 72, "2", "OBO Cache Lookup", "Tenant + Role Keyed", "<5ms Instant $0 Hit", GREEN, GREEN_BG)
    _box(d, 388, 158, 162, 72, "3", "Decision Router", "Deterministic First", "Scores Task Complexity", BLUE, BLUE_BG)
    _box(d, 576, 158, 146, 72, "4A", "Pure Code / SQL", "Exact Math & Rules", "$0 LLM  |  <5ms Exact", TEAL, TEAL_BG)

    _box(d, 64, 38, 196, 74, "4B", "System 1 (Fast LLM)", "60%+ Routine Traffic", "Low Cost  |  Sub-Second", TEAL, TEAL_BG)
    _box(d, 294, 38, 196, 74, "4C", "System 2 (Flagship)", "Deep Multi-Step Logic", "Fallback Breaker Ready", PURPLE, PURPLE_BG)
    _box(d, 524, 38, 198, 74, "5", "Verified Response", "<10ms Output Guardrail", "Structured Audit Metrics", NAVY, BLUE_BG)

    _arrow(d, 176, 194, 202, 194, "Safe", GREEN, label_dy=12)
    _arrow(d, 362, 194, 388, 194, "Miss", SLATE, label_dy=12)
    _arrow(d, 550, 194, 576, 194, "Math", TEAL, label_dy=12)
    _arrow(d, 440, 158, 180, 112, "Routine", TEAL, label_dx=-25, label_dy=4)
    _arrow(d, 485, 158, 395, 112, "Complex", PURPLE, label_dx=14, label_dy=4)
    _under_arrow(d, 162, 38, 623, 38, y_lane=14, label="System 1 Out", color=TEAL)
    _arrow(d, 490, 75, 524, 75)
    _arrow(d, 648, 158, 648, 112)
    return d


def main() -> None:
    builders = [
        ("01_stateful_multi_agent_hitl.png", diag_01_stateful_agent),
        ("02_zero_trust_rbac_hybrid_rag.png", diag_02_rbac_hybrid_rag),
        ("03_centralized_mcp_saga_gateway.png", diag_03_mcp_gateway),
        ("04_finops_caching_failover_guardrails.png", diag_04_cost_governance),
        ("05_adaptive_agentic_rag_abstain.png", diag_05_agentic_rag),
        ("06_llmops_pass3_ragas_cicd_gate.png", diag_06_llmops_cicd),
        ("07_dual_process_decision_gateway.png", diag_07_dual_process),
    ]
    for filename, fn in builders:
        out_path = OUT_DIR / filename
        _save_png(fn(), out_path)
        print(f"Generated: {out_path}")


if __name__ == "__main__":
    main()
