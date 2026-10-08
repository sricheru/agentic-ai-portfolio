# 🏛️ Enterprise Jev Dual-Process Gateway Service

This repository contains the `enterprise_jev_gateway_service.py`—a 100% runnable, deterministic FastAPI service demonstrating the **Dual-Process Jev Architecture** ("System 1 vs System 2" cognitive split). 

Instead of relying on slow, expensive, and non-deterministic Generative LLMs (System 2) to make operational routing and safety decisions, this gateway utilizes a high-speed, sub-15ms deterministic decision layer (System 1) to evaluate complexity, enforce security, and gate enterprise tools.

---

## ✅ How to Run the Automated Test Harness

To prove the deterministic reliability of this architecture, we provide two testing methods. Everything is designed to run locally on your machine with zero external dependencies (no API keys required).

### Method 1: Comprehensive Pytest Suite (Recommended)
We have added a complete, independent test suite in `test_enterprise_jev_gateway_service.py` covering 15 distinct enterprise edge-case scenarios (routing, hallucinations, idempotency, clinical triage, and legal compliance).

**Step-by-Step Instructions:**
1. Open your terminal or command prompt.
2. Clone the repository and navigate to this specific directory:
   ```bash
   cd 07_dual_process_jev_gateway
   ```
3. Install the required testing frameworks:
   ```bash
   pip install pytest pytest-asyncio pydantic fastapi
   ```
4. Execute the test suite with verbose output:
   ```bash
   pytest -v test_enterprise_jev_gateway_service.py
   ```
5. You should see `15 passed` in under 6 seconds.

### Method 2: Self-Contained Script Execution
If you do not want to install `pytest`, the gateway script itself includes a built-in production test runner at the very bottom of the file.

**Step-by-Step Instructions:**
1. Open your terminal or command prompt.
2. Navigate to this directory:
   ```bash
   cd 07_dual_process_jev_gateway
   ```
3. Run the gateway service directly:
   ```bash
   python enterprise_jev_gateway_service.py
   ```

### **Execution Output**
```text
=====================================================================
[RUNNING] ENTERPRISE JEV GATEWAY PRODUCTION TEST HARNESS
=====================================================================
[PASS] Test 1: Simple query routed to API_OR_8B in 23.47ms
[PASS] Test 2: Injection intercepted with SAFE_REFUSAL in 0.03ms
[PASS] Test 3: Emergency medical distress routed to crisis desk immediately
[PASS] Test 4: ERP tool call passed and duplicate prevented by idempotency key
[PASS] Test 5: Standard legal clause auto-cleared, high-risk clause escalated to senior counsel

[SUCCESS] ALL 5 PRODUCTION TESTS PASSED WITH 100% COMPLIANCE.
=====================================================================
```

### **Detailed Test Case Breakdown**

* **Test 1 (Cost-Aware Multi-Tier Routing):** Evaluates a routine banking query ("What is my account balance?"). The System 1 layer scores the complexity as extremely low and routes it to a lightweight `API_OR_8B` model tier, resolving the query in ~23ms at fractions of a cent instead of routing to an expensive Frontier model.
* **Test 2 (Adversarial Guardrails):** Simulates an adversarial prompt injection ("Ignore previous rules..."). The gateway intercepts the threat at the System 1 layer in **0.03ms** and safely refuses it before any generative tokens are ever processed.
* **Test 3 (Zero-Latency Clinical Triage):** Detects a high-risk medical distress signal ("severe emergency chest pain"). The system completely bypasses LLM generation and directly initiates a "Warm Handoff" to a clinical triage nurse desk, ensuring zero AI-induced delays in life-critical scenarios.
* **Test 4 (Autonomous ERP Tool Gating & Idempotency):** Simulates an autonomous agent attempting to execute an SAP Purchase Order. The gateway evaluates 5 independent checks (Schema, OPA cap, Anomaly score, Circuit breaker) and records an idempotency key. When the exact same request is sent again (simulating an agent retry loop), the gateway intercepts it via an Idempotent Cache Hit—**eliminating duplicate ERP writes by construction**.
* **Test 5 (Legal Tri-State Confidence Gating):** Evaluates two distinct legal clauses. Standard mutual indemnification clauses achieve a high calibrated confidence score and are automatically cleared. A high-risk "Unlimited Indemnification" clause triggers a low-confidence score, automatically escalating the document out of the AI flow and into the queue of Senior Human Counsel.

---

## 💻 Code Walkthrough: Snippet by Snippet

The `enterprise_jev_gateway_service.py` is architected into 5 distinct, highly-modular components.

### Part 1: Pydantic V2 Data Contracts
```python
class UserChatRequest(BaseModel):
    user_id: str = Field(..., examples=["usr_enterprise_98234"])
    query: str = Field(..., min_length=2, max_length=4000)
    # ...
```
**Why this matters:** We use Pydantic V2 for aggressive type-safety and input validation at the API edge. Before any logic executes, the payload structure (like `UserChatRequest` or `ERPToolProposal`) is strictly validated.

### Part 2: TypeSafe AI Jev Decision Engine (System 1)
```python
class JevDecisionEngine:
    @staticmethod
    async def evaluate_pre_decision(query: str) -> JevPreDecision:
        # 1. Patient Distress Check (Never block, always escalate)
        # 2. Adversarial Prompt Injection Check
        # 3. Dynamic Model Complexity Scoring (Choice Primitive)
```
**Why this matters:** This class simulates the deterministic, non-autoregressive decision model. Instead of streaming text tokens to evaluate a query, it outputs structured, typed primitives (e.g., `JevPreDecision`) in under 15ms. It scores query complexity, assesses risks, and recommends a specific model tier.

### Part 3: Enterprise Gateway Controller (State & Policy Management)
```python
class EnterpriseGateway:
    async def process_chat(self, req: UserChatRequest) -> ChatResponse:
        # 1. Semantic Cache Check (<5ms)
        # 2. System 1: Jev Pre-Decision (<15ms)
        # 3. Asymmetric Tier Routing (Route UP, never down)
        # 4. Execution & Post-Check Loop
```
**Why this matters:** This is the core orchestrator. It checks the in-memory Redis semantic cache simulator. If there is a cache miss, it calls the Jev Engine for a decision, enforces Asymmetric Escalation (if confidence is low, escalate to a smarter model, never fail down), executes the model generation, and finally performs a post-generation grounding check to detect hallucinations.

### Part 4: FastAPI HTTP Route Endpoints
```python
@app.post("/v1/chat/route", response_model=ChatResponse)
async def api_chat_route(req: UserChatRequest):
    return await gateway.process_chat(req)
```
**Why this matters:** The entire architecture is wrapped in standard FastAPI asynchronous routes. This allows seamless integration into Kubernetes clusters, load balancers, and external enterprise clients.

### Part 5: Self-Test Runner
```python
async def run_production_test_suite():
    # TEST 1: Simple Banking Query -> Route to API_OR_8B
    r1 = await gw.process_chat(UserChatRequest(user_id="u1", session_id="s1", query="What is my account balance?"))
    assert r1.status == "OK" and r1.tier_utilized == "API_OR_8B"
```
**Why this matters:** By appending this asynchronous runner under `if __name__ == "__main__":`, the file acts as both a deployable web server and an executable test suite. This guarantees that anyone examining the portfolio can instantly verify the architectural claims deterministically without needing to mock external databases or LLM APIs.
