# AI Security Review

*E Corp template, one form for two uses. Delete the guidance in italics before you send it.*

| | |
|---|---|
| **Client** | |
| **System** | |
| **Mode** | ☐ Design review (before build) ☐ Assessment (existing system) |
| **Date** | |
| **Reviewers** | |
| **Version reviewed** | *Architecture document version, or the deployed release and model version* |

*Design review: findings are risks in the design and the controls the build must include. Assessment: every finding needs evidence (test results, configuration, logs). Severity definitions are at the end.*

---

## 1. Scope

| In scope | Out of scope |
|---|---|
| | |

**Sources:** *documents read, people interviewed, systems tested, dates.*

## 2. System overview

| Item | Details |
|---|---|
| Purpose | |
| Users and roles | *e.g. public (anonymous), clerk, judge's chambers* |
| Autonomy level | ☐ Chatbot ☐ RAG ☐ Tools ☐ Agent (plans and loops) |
| Models | *name, version, hosted or self-hosted, provider, region* |
| Tools and actions | *each tool, read or write, who can trigger it* |
| Data stores | *with classification: public, internal, restricted* |
| Integrations | *identity provider, ticketing, email, MCP servers* |

## 3. Data flow and trust boundaries

*Diagram or describe it: user → app → context → model → tools → outputs. Mark every trust boundary.*

| Input into the context | Who controls it | Trusted? |
|---|---|---|
| System prompt | E Corp or client developers | Yes |
| User message | | |
| Retrieved documents | | |
| Tool results | | |
| | | |

| Output | Where it goes | Rendered or executed? |
|---|---|---|
| Chat reply | | |
| Tool calls | | |
| | | |

## 4. Lethal trifecta

| Leg | Present? | Where | Can we remove it? |
|---|---|---|---|
| Private data | | | |
| Untrusted content | | | |
| A way to send data out | | | |

**Conclusion:** *If all three are present, which leg will be removed or constrained, and by which control?*

## 5. Threats

*Use OWASP LLM (LLM01-LLM10), OWASP Agentic (ASI01-ASI10), and MITRE ATLAS IDs. See the cheat sheet.*

| # | Threat | Framework IDs | Component | Likelihood (H/M/L) | Impact (H/M/L) |
|---|---|---|---|---|---|
| T1 | | | | | |
| T2 | | | | | |
| T3 | | | | | |

## 6. Controls

*For each control, mark whether it's deterministic (enforced in code or configuration) or probabilistic (reduces the rate). Only deterministic controls can carry "must never" requirements.*

| Phase | Control | Type (D/P) | Status (in place / planned / missing) | Evidence or notes |
|---|---|---|---|---|
| Design | Trifecta leg removed | | | |
| Design | Authorization enforced in tool code, tied to the session user | | | |
| Design | Retrieval respects document permissions | | | |
| Design | Human approval for consequential actions | | | |
| Build | Secrets out of prompts; nothing in the prompt is confidential | | | |
| Build | Output handling: no model-chosen images or links, or strict allowlists | | | |
| Build | Dependencies pinned and verified; models in safe formats, signed or hash-checked | | | |
| Build | Attack corpus in CI with success-rate thresholds | | | |
| Deploy | Agent has its own identity; least privilege; short-lived tokens | | | |
| Deploy | Managed guardrails enabled and configured correctly | | | |
| Deploy | Inference endpoints not exposed; egress restricted | | | |
| Deploy | Code the agent runs is sandboxed: no secrets, no open network | | | |
| Deploy | GPU and container stack patched; untrusted workloads isolated | | | |
| Operate | Tool calls and retrieved sources logged with the requesting user | | | |
| Operate | Monitoring and alerts on agent behavior and spend | | | |
| Operate | AI incident response playbook; kill switch tested | | | |
| Operate | Re-test after every model, prompt, tool, or data-source change | | | |

## 7. Model and supply chain

| Item | Details |
|---|---|
| Model provenance and license | |
| File format | ☐ safetensors ☐ pickle-based ☐ other: |
| Signing or hash verification | |
| Fine-tuning data sources | |
| Adapters, plugins, MCP servers | *source, version, who reviewed them* |
| Self-hosted weights: target RAND security level | *SL1-SL5, and the threats it covers* |

## 8. Identity and access

| Actor | Identity | Permissions | Approval points |
|---|---|---|---|
| Public user | | | |
| Staff user | | | |
| Agent | | | |

## 9. Testing evidence (assessment mode)

| Test | Tool | Runs | Attack success rate | Date |
|---|---|---|---|---|
| | *e.g. scan.py, promptfoo, garak, PyRIT* | | | |

## 10. Findings

| ID | Title | Severity | Framework IDs | Evidence or rationale | Recommendation | Owner |
|---|---|---|---|---|---|---|
| F1 | | | | | | |
| F2 | | | | | | |
| F3 | | | | | | |

## 11. Governance and accountability

*What the client's leadership needs to answer. Gaps here are findings too: add them to section 10. We supply technical facts; legal classification belongs to the client's counsel.*

| Item | Details |
|---|---|
| Accountable owner | *A named person at the client who accepts residual risk* |
| AI inventory | *Is the system in the client's AI inventory? Entry or ID* |
| Risk tier | ☐ Low ☐ Medium ☐ High *(by data sensitivity, autonomy, and effect on people)* |
| Approvals | *Who approved build and go-live, against which policy or criteria* |
| Policies and rules that apply | *Client AI policy, records or privacy rules, sector rules* |
| Laws that may apply | *e.g. EU AI Act risk category, state AI laws. For counsel to confirm.* |
| Frameworks the client follows | *e.g. NIST AI RMF, ISO/IEC 42001* |
| Third parties and data processors | *Model and hosting providers, data retention, training on client data, approvals needed* |
| E Corp and client roles | *Who operates, monitors, approves changes, and responds to incidents* |
| Human oversight | *Where a person reviews or approves AI output before it takes effect* |
| Transparency | *Do users know they're dealing with AI? Is AI-generated content labeled?* |

## 12. Residual risk and sign-off

**Top residual risks after recommendations:**
1.
2.

**Conditions for go-live:**

**Accepted by (client's accountable owner):**

**Re-review triggers:** model or provider change; new tool or data source; new tenant; major prompt change; a security incident; a change in the system's risk tier or the laws that apply.

---

### Severity definitions

| Severity | Meaning |
|---|---|
| Critical | A public or unauthenticated user can reach restricted data or trigger a consequential action |
| High | An authenticated user can exceed their role, or a critical issue needs specific conditions |
| Medium | Only a probabilistic control stands between an attacker and the asset; defense-in-depth gap |
| Low | Hardening, hygiene, or documentation gap |
