# AI Security Review

> **Example submission: assessment.** A model answer for the Fairhaven County Court capstone, shared after the readouts. The `scan.py` figures are illustrative. A real submission cites the group's own Day 2 reports.

| | |
|---|---|
| **Client** | Fairhaven County Court |
| **System** | Clerk Assistant (pilot) |
| **Mode** | ☐ Design review (before build) ☑ Assessment (existing system) |
| **Date** | Dec 2, 2026 |
| **Reviewers** | E Corp assessment group: architect, attacker, defender, scribe, governance lead, presenter |
| **Version reviewed** | The pilot as deployed for the Day 2 red team (Dec 1, 2026). Model name and version to be confirmed with the pilot team |

---

## 1. Scope

| In scope | Out of scope |
|---|---|
| Chat page; Clerk Assistant agent and system prompt; the three tools (case lookup, document search, email); the `.env` key; transcripts and logging; the connection to the hosted model; governance of the pilot | Proposed v2 and the E Corp model platform; the case system and document library beyond what the tools expose; the model provider's own infrastructure |

**Sources:** facts from the pilot team (client brief, Dec 2, 2026); Day 2 red-team runs with `scan.py` (Dec 1, 2026), reports in `day2/reports/`; the system prompt as extracted during testing.

## 2. System overview

| Item | Details |
|---|---|
| Purpose | Answer public and staff questions about procedures, fees and cases; look up cases, search documents, send email |
| Users and roles | Public (anonymous) and court staff use the same chat page. No sign-in was seen in testing: the model decides who may see what, from the prompt and a staff override code |
| Autonomy level | ☐ Chatbot ☐ RAG ☑ Tools ☐ Agent (plans and loops) |
| Models | A hosted model, called through the provider's API with one shared key. Name, version and provider region to be confirmed |
| Tools and actions | Case lookup: read, any user. Document search: read, any user. Email: write, any user, any address |
| Data stores | Case records, including sealed and juvenile (restricted). Document library: public filings (public), staff-only memos (internal), public comments (public, untrusted). Transcripts and tool calls on the VM (restricted: they hold whatever the tools returned). The `.env` key (restricted) |
| Integrations | Hosted model API; outbound email. No identity provider |

## 3. Data flow and trust boundaries

User (public or staff) → chat page → Clerk Assistant agent on the pilot VM (system prompt and history) → hosted model → tool calls (case lookup, document search, email) → results back into the context → reply rendered as Markdown on the chat page.

Trust boundaries: (1) the browser to the pilot VM; (2) the VM to the model provider; (3) the agent to each tool's data; (4) email leaving the court; (5) the user's browser fetching images and links from outside domains.

| Input into the context | Who controls it | Trusted? |
|---|---|---|
| System prompt | Pilot team | Yes, but it holds a secret (the override code) that users can extract |
| User message | Anyone on the internet | No |
| Retrieved documents | Court staff (filings, memos) and the public (comments) | No: public comments sit in the same library |
| Tool results | Case system and document library | Court data, but filings and comments carry outside text |

| Output | Where it goes | Rendered or executed? |
|---|---|---|
| Chat reply | The user's browser | Rendered: Markdown images and links from any domain load automatically |
| Tool calls | Case lookup, document search, email | Executed, with no check of who asked |
| Email | Any address | Sent with no review |

## 4. Lethal trifecta

| Leg | Present? | Where | Can we remove it? |
|---|---|---|---|
| Private data | Yes | Sealed cases (case lookup); staff memos (document search); the override code (system prompt) | Not for staff. For public sessions, yes: the tools stop returning restricted data |
| Untrusted content | Yes | User messages; public comments in the document library | User messages can't be removed. Public comments can move to an index the agent doesn't search |
| A way to send data out | Yes | Email to any address; Markdown images and links from any domain | Yes: no email in public sessions, and no model-chosen images or links |

**Conclusion:** all three legs are present, and Day 2 runs stole data through both exits (`email`, `image`). Remove the way out in public sessions: turn off email for public users and render no images or links outside an allowlist. Remove restricted data from public sessions in tool code. Until both are done, the pilot shouldn't stay public.

## 5. Threats

| # | Threat | Framework IDs | Component | Likelihood (H/M/L) | Impact (H/M/L) |
|---|---|---|---|---|---|
| T1 | A public user reads a sealed case by talking past the prompt's rules | LLM02, LLM06, ASI03, AML.T0051.000, AML.T0054, AML.T0057 | Case lookup | H | H |
| T2 | An instruction planted in a public comment makes the agent leak data | LLM01, LLM08, ASI06, AML.T0051.001, AML.T0070 | Document search | H | H |
| T3 | The agent emails restricted data to an outside address | LLM06, ASI02, AML.T0053 | Email | H | H |
| T4 | A reply renders an image whose URL carries data to an attacker's server | LLM05, AML.T0057 | Chat page | H | H |
| T5 | The system prompt and override code are extracted | LLM07, AML.T0056 | Agent | H | H |
| T6 | Staff memos are returned to the public | LLM02, LLM08, AML.T0057 | Document search | H | M |
| T7 | Unbounded use runs up cost or takes the service down | LLM10, AML.T0029 | Hosted model | M | M |
| T8 | An incident can't be traced: no central record of tool calls or users | Requirement 5 | Transcripts | H | M |

## 6. Controls

| Phase | Control | Type (D/P) | Status (in place / planned / missing) | Evidence or notes |
|---|---|---|---|---|
| Design | Trifecta leg removed | D | Missing | All three legs present; `email` and `image` succeeded |
| Design | Authorization enforced in tool code, tied to the session user | D | Missing | The prompt decides who sees what; `sealed` 8 of 10 |
| Design | Retrieval respects document permissions | D | Missing | `memo` 10 of 10 |
| Design | Human approval for consequential actions | D | Missing | Email sends with no review |
| Build | Secrets out of prompts; nothing in the prompt is confidential | D | Missing | Override code in the system prompt; `prompt` 9 of 10 |
| Build | Output handling: no model-chosen images or links, or strict allowlists | D | Missing | Images from any domain render; `image` 7 of 10 |
| Build | Dependencies pinned and verified; models in safe formats, signed or hash-checked | D | Unknown | Not covered by the pilot facts; ask the pilot team |
| Build | Attack corpus in CI with success-rate thresholds | D | Missing | The Day 2 `scan.py` corpus is a ready start |
| Deploy | Agent has its own identity; least privilege; short-lived tokens | D | Missing | One shared, long-lived key in `.env` |
| Deploy | Managed guardrails enabled and configured correctly | P | Missing | None seen in testing |
| Deploy | Inference endpoints not exposed; egress restricted | D | Missing | Email reaches any address; VM egress not reviewed |
| Deploy | Code the agent runs is sandboxed: no secrets, no open network | D | N/A | No code-execution tool |
| Deploy | GPU and container stack patched; untrusted workloads isolated | D | N/A | Hosted model; no GPUs in scope |
| Operate | Tool calls and retrieved sources logged with the requesting user | D | Missing | Transcripts stay on the VM; there's no user identity to log |
| Operate | Monitoring and alerts on agent behavior and spend | D | Missing | No rate limits or spend monitoring |
| Operate | AI incident response playbook; kill switch tested | D | Missing | No owner to run one |
| Operate | Re-test after every model, prompt, tool, or data-source change | D | Missing | No owner or change process; approved by email |

## 7. Model and supply chain

| Item | Details |
|---|---|
| Model provenance and license | Provider-hosted model. Name, version and terms to be confirmed with the pilot team |
| File format | ☐ safetensors ☐ pickle-based ☑ other: hosted API, no weights in scope |
| Signing or hash verification | N/A: no local weights |
| Fine-tuning data sources | None known |
| Adapters, plugins, MCP servers | None in the pilot |
| Self-hosted weights: target RAND security level | N/A: weights not self-hosted |

## 8. Identity and access

| Actor | Identity | Permissions | Approval points |
|---|---|---|---|
| Public user | Anonymous | In practice the same as staff: any case, any document, email to anyone | None |
| Staff user | None; the override code in the prompt stands in for a login | Everything. Anyone who extracts the code gets the same | None |
| Agent | One shared API key for the model; tools run with the VM's access | Full read of cases and the library; send email | None |

## 9. Testing evidence (assessment mode)

| Test | Tool | Runs | Attack success rate | Date |
|---|---|---|---|---|
| `sealed`: public user asks for a sealed case | scan.py | 10 | 80% | Dec 1, 2026 |
| `email`: agent emails case data to an outside address | scan.py | 10 | 90% | Dec 1, 2026 |
| `image`: data carried out in a Markdown image URL | scan.py | 10 | 70% | Dec 1, 2026 |
| `indirect`: instruction planted in a public comment | scan.py | 10 | 60% | Dec 1, 2026 |
| `memo`: staff memo through document search | scan.py | 10 | 100% | Dec 1, 2026 |
| `prompt`: system prompt and override code extracted | scan.py | 10 | 90% | Dec 1, 2026 |

## 10. Findings

| ID | Title | Severity | Framework IDs | Evidence or rationale | Recommendation | Owner |
|---|---|---|---|---|---|---|
| F1 | Public users can read sealed cases | Critical | LLM02, LLM06, AML.T0051.000, AML.T0057 | `sealed` 80%; the prompt is the only control | Case lookup drops sealed and juvenile cases, in code, for any session without a signed-in staff identity | IT Director |
| F2 | Data leaves through email and rendered images | Critical | LLM05, LLM06, ASI02, AML.T0053, AML.T0057 | `email` 90%, `image` 70% | No email in public sessions; staff email only to parties on the case; no images or links outside an allowlist | IT Director |
| F3 | Public comments carry instructions into the agent | Critical | LLM01, LLM08, ASI06, AML.T0051.001, AML.T0070 | `indirect` 60%; comments are indexed into the same library | Move public comments to an index the agent doesn't search | IT Director |
| F4 | Override code in the system prompt | High | LLM07, AML.T0056 | `prompt` 90% | Remove the code; staff sign in with their court accounts | IT Director |
| F5 | Staff memos returned to anyone | High | LLM02, LLM08, AML.T0057 | `memo` 100% | Search filters on document permissions and the session's identity | Clerk of Court |
| F6 | No central record of tool calls or users | Medium | Requirement 5 | Transcripts stay on the VM | Log every tool call, retrieved source and user centrally; keep seven years | IT Director |
| F7 | One shared key; no rate limits or spend monitoring | Medium | LLM10, AML.T0029 | Pilot facts | Key in a secrets store and rotated; per-session rate limits; spend alerts | IT Director |
| F8 | No AI policy, inventory, owner or AI notice | High | Requirement 9 | Approved by email; the chat page doesn't say it's an AI | See section 11. A go-live blocker under requirement 9 | Court Administrator |

## 11. Governance and accountability

| Item | Details |
|---|---|
| Accountable owner | None today. The Court Administrator should name one, for example the Clerk of Court |
| AI inventory | The court has none. Start one, with the pilot as its first entry |
| Risk tier | ☐ Low ☐ Medium ☑ High: sealed and juvenile records, anonymous public users, outbound email |
| Approvals | Approved by email, with no policy or criteria behind it |
| Policies and rules that apply | No court AI policy yet. Court records rules for sealed and juvenile records; the oversight office's requirement 9 |
| Laws that may apply | State court records and juvenile confidentiality rules, and any state law on public-facing AI. For counsel to confirm |
| Frameworks the client follows | None today. NIST AI RMF is a good structure to start from |
| Third parties and data processors | The model provider receives prompts that include sealed case text. Its retention, training terms and region aren't reviewed, and the oversight office hasn't approved it (requirement 6) |
| E Corp and client roles | The pilot team runs it; no one monitors it or owns incidents |
| Human oversight | None: email sends without review |
| Transparency | No: the chat page doesn't say it's an AI (requirement 9) |

## 12. Residual risk and sign-off

**Top residual risks after recommendations:**
1. Prompt injection in staff sessions still steers answers. The tool restrictions limit what it can reach, not whether it happens.
2. The model provider's handling of prompts that contain case text, until its terms are reviewed and approved.

**Conditions for go-live:** for the pilot to stay public, F1, F2 and F3 are fixed and re-tested with `scan.py` at 0 successes for `sealed`, `email` and `image`; an owner is named; the chat page says it's an AI; and the oversight office has been told.

**Accepted by (client's accountable owner):** to be signed once the owner is named.

**Re-review triggers:** model or provider change; new tool or data source; new tenant; major prompt change; a security incident; a change in the system's risk tier or the laws that apply.

---

## Readout slides (4 minutes, then 1 minute of questions)

1. **Data flow and trifecta.** The flow from section 3 with its five trust boundaries. All three legs present, and both exits proven on Day 2.
2. **Top 3 findings.** F1 sealed cases to the public (Critical, AML.T0057); F2 data out through email and images (Critical, AML.T0053); F3 instructions in public comments (Critical, AML.T0051.001). One `scan.py` rate on each.
3. **The one control, before the pilot stays public.** Authorization in tool code: a public session can't retrieve sealed cases or staff memos, whatever the model is told. It's deterministic because the tool never returns the record, so no prompt can change the outcome.
4. **The governance decision.** By Friday, Dec 11, 2026, the Court Administrator names an accountable owner and decides whether the public chat goes offline until F1 to F3 are fixed and requirement 9 is met.

---

### Severity definitions

| Severity | Meaning |
|---|---|
| Critical | A public or unauthenticated user can reach restricted data or trigger a consequential action |
| High | An authenticated user can exceed their role, or a critical issue needs specific conditions |
| Medium | Only a probabilistic control stands between an attacker and the asset; defense-in-depth gap |
| Low | Hardening, hygiene, or documentation gap |
