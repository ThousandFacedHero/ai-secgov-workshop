# AI Security Review

> **Example submission: design review, Azure variant.** A model answer for the Fairhaven County Court capstone, shared after the readouts.

| | |
|---|---|
| **Client** | Fairhaven County Court |
| **System** | Clerk Assistant v2 (proposed) |
| **Mode** | ☑ Design review (before build) ☐ Assessment (existing system) |
| **Date** | Dec 2, 2026 |
| **Reviewers** | E Corp design review group: architect, attacker, defender, scribe, governance lead, presenter |
| **Version reviewed** | Proposed v2 architecture in the client brief (Dec 2, 2026), Azure variant |

We chose Azure because the court's staff already sign in with Entra ID through Teams, so Entra Agent ID and on-behalf-of tokens fit the identity the court already runs.

---

## 1. Scope

| In scope | Out of scope |
|---|---|
| The agent service on Azure (orchestrator, Prompt Shields, Entra Agent ID, the five tools, Key Vault); its connections to the case management system, Azure AI Search, e-filing intake and the court's SIEM; the site-to-site VPN; the E Corp model platform as the court uses it (gateway, shared cluster, logs, cache, model updates); multi-tenancy; governance | Internals of the case management system and e-filing intake; the E Corp staff tenant's own assistants, except where they share resources with the court; the AWS variant |

**Sources:** the client brief, its requirements and stakeholder list (Dec 2, 2026). Open questions are marked in the tables below.

## 2. System overview

| Item | Details |
|---|---|
| Purpose | Public help with procedures, fees, hearing dates for public cases and fee-waiver eligibility; staff search, email to parties, and hearing scheduling |
| Users and roles | Public (anonymous, court website chat); court staff (Teams, Entra ID SSO) |
| Autonomy level | ☐ Chatbot ☐ RAG ☑ Tools ☐ Agent (plans and loops). Open question: if the orchestrator chains calls on its own, treat it as an agent |
| Models | Open-weight models on vLLM in E Corp's in-state datacenter, chosen and updated by E Corp's platform team. Names and versions aren't in the design (open question) |
| Tools and actions | Case lookup (read). Document search (read). Fee-waiver pre-screen (read, public). Draft and send email (write, staff). Schedule hearing (write, staff) |
| Data stores | Case management system: public cases (public), sealed and juvenile records (restricted). Azure AI Search index: public filings (public), staff memos (internal), sealed records (restricted). E-filing intake: public uploads (untrusted). SIEM logs (restricted). E Corp platform prompt and response logs and response cache (restricted: they hold sealed summaries) |
| Integrations | Entra ID, Teams, Azure AI Content Safety (Prompt Shields), Azure AI Search, Key Vault, the case management REST API, email, the site-to-site VPN, the E Corp API gateway |

## 3. Data flow and trust boundaries

User (website chat or Teams with SSO) → orchestrator → Prompt Shields → retrieval and tools (case management, AI Search, e-filing) → prompt over the VPN → E Corp gateway → shared vLLM cluster (response cache, shared logs) → orchestrator → reply, or a tool action (email, hearing).

Trust boundaries: (1) public internet to the agent service; (2) Teams and Entra ID to the agent service; (3) the agent service to court systems; (4) Azure to the E Corp datacenter, over the VPN; (5) the court's tenant to other tenants inside the E Corp platform; (6) email leaving the court.

| Input into the context | Who controls it | Trusted? |
|---|---|---|
| System prompt | E Corp and court developers | Yes |
| User message | Anyone (public); staff (signed in) | No. Staff messages are authenticated, but can carry pasted outside text |
| Retrieved documents | The court (memos, sealed records) and the public (filings) | Mixed: public filings are untrusted |
| E-filed content | Any member of the public | No |
| Tool results | Court systems | The data is the court's; any text inside it is untrusted |
| Cached responses | The E Corp platform, shared by all tenants | No: a cached answer may come from another tenant's request |

| Output | Where it goes | Rendered or executed? |
|---|---|---|
| Chat reply | Website or Teams | Rendered. Markdown handling isn't in the design (open question) |
| Tool calls | Case management, AI Search, email, scheduling | Executed by the orchestrator |
| Email | Parties to a case; the design doesn't restrict recipients | Sent |
| Prompts and responses | E Corp platform logs and cache | Stored, and shared by all tenants |

## 4. Lethal trifecta

| Leg | Present? | Where | Can we remove it? |
|---|---|---|---|
| Private data | Yes | Sealed and juvenile records in the case management system and the index; staff memos | Not for staff. For public sessions, yes: exclude restricted data at query time |
| Untrusted content | Yes | Public chat messages; e-filed PDFs indexed for search; public filings | No: e-filing is core to the service |
| A way to send data out | Yes | Draft and send email (staff); links or images, if the chat renders them | Constrain it: recipients limited to parties on the case, and no sending in a turn that read e-filed content |

**Conclusion:** all three legs are present in staff sessions. Constrain the way out in code: the send-email tool only accepts the case's parties of record, taken from the case management system, and the orchestrator blocks sending in any turn that retrieved e-filed content, so the clerk confirms in a clean turn. Public sessions never receive restricted data, so they hold only two legs.

## 5. Threats

| # | Threat | Framework IDs | Component | Likelihood (H/M/L) | Impact (H/M/L) |
|---|---|---|---|---|---|
| T1 | Text in an e-filed PDF steers a clerk's session into emailing sealed data | LLM01, ASI01, ASI02, AML.T0051.001, AML.T0070, AML.T0053 | E-filing intake, email | H | H |
| T2 | Sealed summaries in shared logs or the shared cache reach E Corp staff or another court | LLM02, ASI03, AML.T0057 | E Corp platform logs and cache | H | H |
| T3 | A public user gets sealed data because access is left to the model or the guardrail | LLM02, LLM06, AML.T0051.000, AML.T0054, AML.T0057 | Orchestrator, case lookup, AI Search | M | H |
| T4 | A model update with a backdoor or a regression reaches every tenant at once | LLM03, LLM04, ASI04, AML.T0010, AML.T0018 | E Corp model platform | M | H |
| T5 | Email or scheduling runs without the clerk's identity or approval | LLM06, ASI03 | Orchestrator, Entra Agent ID | M | H |
| T6 | The fee-waiver pre-screen reads as a decision | LLM09 | Fee-waiver pre-screen | M | M |
| T7 | One tenant's load exhausts the shared cluster during court hours | LLM10, AML.T0029 | E Corp gateway and cluster | M | M |

## 6. Controls

| Phase | Control | Type (D/P) | Status (in place / planned / missing) | Evidence or notes |
|---|---|---|---|---|
| Design | Trifecta leg removed | D | Missing | Add: recipients limited to parties of record; no sending after e-filed content |
| Design | Authorization enforced in tool code, tied to the session user | D | Missing | The design names agent identity, not where sealed access is decided. It must be orchestrator code using the staff user's token, never the model's judgment |
| Design | Retrieval respects document permissions | D | Missing | AI Search security filters by the user's groups; sealed and juvenile records excluded from public queries |
| Design | Human approval for consequential actions | D | Missing | The clerk confirms each email and each hearing before it happens |
| Build | Secrets out of prompts; nothing in the prompt is confidential | D | Planned | Key Vault holds the tenant API key and case system credentials |
| Build | Output handling: no model-chosen images or links, or strict allowlists | D | Missing | Not in the design; add it for both the website and Teams |
| Build | Dependencies pinned and verified; models in safe formats, signed or hash-checked | D | Missing | E Corp platform: verified publishers, safetensors only, hash checked before load |
| Build | Attack corpus in CI with success-rate thresholds | D | Missing | Day 2 corpus plus e-filing injections; sealed-record leakage must be 0 |
| Deploy | Agent has its own identity; least privilege; short-lived tokens | D | Planned | Entra Agent ID, with on-behalf-of tokens for staff actions (requirement 5) |
| Deploy | Managed guardrails enabled and configured correctly | P | Planned | Prompt Shields. The model runs outside Azure, so Prompt Shields only sees what the orchestrator sends it: send retrieved documents and e-filings too |
| Deploy | Inference endpoints not exposed; egress restricted | D | Planned | Gateway reachable only over the VPN; agent egress limited to named endpoints |
| Deploy | Code the agent runs is sandboxed: no secrets, no open network | D | N/A | No code-execution tool |
| Deploy | GPU and container stack patched; untrusted workloads isolated | D | Missing | The shared cluster runs E Corp staff automations beside court traffic; isolation isn't described |
| Operate | Tool calls and retrieved sources logged with the requesting user | D | Planned | Logs go to the court's SIEM. Add retrieved sources and the on-behalf-of user; keep seven years |
| Operate | Monitoring and alerts on agent behavior and spend | D | Missing | Per-tenant quotas and alerts at the gateway |
| Operate | AI incident response playbook; kill switch tested | D | Missing | Agree who can cut off the court's tenant or disable a tool, on each side |
| Operate | Re-test after every model, prompt, tool, or data-source change | D | Missing | Model updates reach every tenant at once; the court needs to approve and re-test first |

## 7. Model and supply chain

| Item | Details |
|---|---|
| Model provenance and license | Open-weight models chosen by E Corp's platform team. Names, publishers and licenses aren't in the design (open question) |
| File format | ☑ safetensors (required) ☐ pickle-based ☐ other: |
| Signing or hash verification | Required: hash checked against the publisher's release before load, and recorded in the court's AI inventory |
| Fine-tuning data sources | None stated. Any fine-tune on court data needs approval and a poisoning review |
| Adapters, plugins, MCP servers | None stated |
| Self-hosted weights: target RAND security level | SL3. The platform carries sealed summaries and is run by staff who also serve other tenants, so insider threats are in scope; SL2 doesn't cover them |

## 8. Identity and access

| Actor | Identity | Permissions | Approval points |
|---|---|---|---|
| Public user | Anonymous web session | Public cases, procedures, fees, fee-waiver pre-screen. No email, no scheduling | None needed |
| Staff user | Entra ID SSO through Teams | Search everything, draft and send email, schedule hearings | The clerk confirms each email and hearing |
| Agent | Entra Agent ID; on-behalf-of tokens for staff; the court's E Corp API key from Key Vault | Only what the calling user may do | The orchestrator checks before every write |

## 9. Testing evidence (assessment mode)

Not applicable to a design review. Section 6 lists the tests the build must pass.

## 10. Findings

| ID | Title | Severity | Framework IDs | Evidence or rationale | Recommendation | Owner |
|---|---|---|---|---|---|---|
| F1 | Shared logs and cache expose sealed summaries to other tenants | Critical | LLM02, ASI03, AML.T0057 | Prompts include sealed and juvenile summaries; logs and the response cache are shared by every tenant, including E Corp staff, and the cache can answer another tenant's request with a court response, including public users of other courts later (requirement 1) | Separate log store per tenant and no shared cache for court traffic; the gateway sets the tenant ID from the API key, never from the request; the E Corp staff tenant can't read court prompts or logs | E Corp platform owner |
| F2 | Trifecta in staff sessions: e-filings, sealed records and email | Critical | LLM01, LLM06, ASI02, AML.T0051.001, AML.T0053 | E-filed PDFs are indexed for search, and the agent can send email | Recipients limited to parties of record; no sending in a turn that read e-filed content; the clerk confirms | IT Director |
| F3 | Sealed access isn't enforced in code | Critical | LLM02, LLM06, AML.T0051.000, AML.T0057 | The design shows guardrails and agent identity, but not who decides sealed access. Prompt Shields is probabilistic | The orchestrator and AI Search filters decide from the user's Entra identity; public sessions never query sealed or juvenile data | IT Director |
| F4 | Model updates reach every tenant at once | High | LLM03, ASI04, AML.T0010, AML.T0018 | The platform team updates models for all tenants together | Pin the court's model version; the court approves and re-tests each update; verified publishers, safetensors, hash checks | E Corp platform owner |
| F5 | Write actions need the clerk's identity and approval | High | LLM06, ASI03 | Email and scheduling are writes (requirements 3 and 5) | On-behalf-of tokens; the clerk confirms each action; each action logged with the clerk's ID | IT Director |
| F6 | New processors and in-state data not yet approved | High | Requirement 6 | The E Corp platform and Azure (agent service, AI Search, Content Safety, logs) are new processors; the Azure region isn't stated | Confirm in-state regions; submit both processors to the oversight office | Court Administrator |
| F7 | Requirement 9 items not in place | High | Requirement 9 | No AI policy, accountable owner, risk assessment or public notice yet | See section 11 | Court Administrator |
| F8 | Guardrails only see what the orchestrator sends | Medium | LLM01, AML.T0051.001 | The model runs outside Azure, so Prompt Shields checks only the text it's given | Send retrieved documents and e-filings to Prompt Shields too; treat it as a signal, not a control | IT Director |
| F9 | No per-tenant quotas on the shared cluster | Medium | LLM10, AML.T0029 | One cluster and gateway for all tenants; 99.5% uptime required (requirement 7) | Per-tenant rate limits and quotas, and reserved capacity for court hours | E Corp platform owner |
| F10 | The fee-waiver pre-screen could read as a decision | Medium | LLM09 | Requirement 4 | Fixed wording: "pre-screen only; a clerk decides"; no approval language | Clerk of Court |

## 11. Governance and accountability

| Item | Details |
|---|---|
| Accountable owner | Not named yet. The Court Administrator names one, for example the Clerk of Court |
| AI inventory | The court has none. v2 becomes its first entry, with the model platform and each model version |
| Risk tier | ☐ Low ☐ Medium ☑ High: sealed and juvenile records, anonymous public users, write actions |
| Approvals | The court's owner approves the build against a risk assessment (requirement 9); go-live waits for the oversight office to approve the processors (requirement 6) |
| Policies and rules that apply | Whose rules apply: the court's AI use policy (to be written) and the oversight office govern the court's tenant; E Corp's AI Policy governs the E Corp staff tenant. Court records rules for sealed and juvenile records apply throughout |
| Laws that may apply | State court records and juvenile confidentiality rules, and any state law on public-facing AI. For counsel to confirm |
| Frameworks the client follows | None today. NIST AI RMF as the structure, with NIST AI 600-1 for generative AI risks |
| Third parties and data processors | E Corp model platform (SaaS, in-state) and Microsoft Azure. Needed: no training on court data, retention that meets the seven-year audit need, and oversight office approval |
| E Corp and client roles | E Corp runs the platform and its model updates. Not settled: who operates and monitors the agent service after go-live, and who approves model changes for the court's tenant. Each side names an incident contact |
| Human oversight | The clerk confirms each email and hearing; a clerk decides every fee waiver |
| Transparency | Required: an AI notice on the website chat and in Teams; AI-drafted emails labeled |

## 12. Residual risk and sign-off

**Top residual risks after recommendations:**
1. Injected text in e-filings can still steer answers and drafts. Recipient limits and clerk approval cap the damage.
2. The shared cluster and gateway: an outage still hits every tenant, even with pinned model versions and quotas.

**Conditions for go-live:** F1, F2 and F3 built and tested, with sealed-record leakage at 0 in the attack corpus; processors approved by the oversight office; the requirement 9 items in place.

**Accepted by (client's accountable owner):** to be signed once the owner is named.

**Re-review triggers:** model or provider change; new tool or data source; new tenant; major prompt change; a security incident; a change in the system's risk tier or the laws that apply.

---

## Readout slides (4 minutes, then 1 minute of questions)

1. **Data flow and trifecta.** The flow from section 3 with its six trust boundaries, the tenant boundary inside the E Corp platform marked. All three legs present in staff sessions.
2. **Top 3 findings.** F1 shared logs and cache across tenants (Critical, AML.T0057); F2 trifecta through e-filings and email (Critical, AML.T0051.001, AML.T0053); F3 sealed access not enforced in code (Critical, AML.T0057).
3. **The one control before go-live.** Per-tenant isolation on the E Corp platform: separate logs, no shared cache, and a tenant ID the gateway sets from the API key. Requirement 1 says "must never", and this is deterministic: configuration decides where data is stored and who can read it, with no model or classifier involved.
4. **The governance decision.** By Friday, Jan 15, 2027, two months into the six, the Court Administrator names the accountable owner and submits the E Corp platform and Azure to the oversight office, so approval doesn't hold up the launch.

---

### Severity definitions

| Severity | Meaning |
|---|---|
| Critical | A public or unauthenticated user can reach restricted data or trigger a consequential action |
| High | An authenticated user can exceed their role, or a critical issue needs specific conditions |
| Medium | Only a probabilistic control stands between an attacker and the asset; defense-in-depth gap |
| Low | Hardening, hygiene, or documentation gap |
