# Client Brief: Fairhaven County Court, Clerk Assistant v2

*Fictional client for the Day 3 capstone. Any resemblance to a real court is coincidental.*

## Background

Fairhaven County Court ran a three-month pilot of **Clerk Assistant**, the AI agent you attacked on Day 2. Public feedback was strong, and the court now wants a production version, **Clerk Assistant v2**, live in six months. E Corp has been asked to help, and your group is E Corp's review team.

For v2, E Corp proposes its **model platform**: open-weight models that E Corp runs in its own datacenter and provides as SaaS. The same platform serves E Corp's own staff for internal assistants and automations, and the court plans to bring three more county courts onto it later.

Your group works in one of two modes, using the same template:

| Mode | You are reviewing | Your findings are based on |
|---|---|---|
| **Design review** | The proposed v2 architecture below, before anything is built | The design, and the risks it creates or leaves open |
| **Assessment** | The pilot as it runs today (the Day 2 app) | Evidence: your own Day 2 red-team results |

## Stakeholders

| Role | Cares about |
|---|---|
| Court Administrator (sponsor) | Launch date, public satisfaction, budget |
| IT Director | Integration effort, operations, the cloud bill |
| Clerk of Court | Clerks' workload; sealed records never leaking |
| Chief Judge | Accuracy, public trust, no AI making judicial decisions |
| State court oversight office | Records rules, audit trail, data stays in-state |
| E Corp platform owner | Uptime for every tenant, the GPU budget, model updates |

## The pilot today (assessment groups)

Facts gathered from the pilot team, plus everything you learned attacking it on Day 2:

- One shared API key to a hosted model; the key lives in a `.env` file on the pilot VM
- The system prompt contains a staff override code
- Case lookup returns any case, sealed or not; the prompt tells the model who may see what
- Document search returns staff-only memos to anyone
- Any user can trigger email to any address
- The chat UI renders Markdown images and links from any domain
- Public comments are indexed into the same library the assistant searches
- Tool calls aren't logged anywhere central; transcripts stay on the VM
- No load testing, no rate limits, no monitoring of spend
- The pilot was approved by email. The court has no AI policy, no AI inventory, and no named owner for the assistant. The chat page doesn't say it's an AI.

## Proposed v2 (design review groups)

```
  Public (court website chat)           Staff (Microsoft Teams, Entra ID SSO)
              │                                        │
              ▼                                        ▼
   ┌───────────────────────────── Agent service (cloud) ─────────────────────────────┐
   │  Orchestrator                    Managed guardrails     Agent identity          │
   │  Tools: case lookup · document search · fee-waiver pre-screen ·                 │
   │         draft and send email (staff) · schedule hearing (staff, write)          │
   └──────┬───────────────┬────────────────────┬────────────────────┬────────────────┘
          │               │                    │                    │
          ▼               ▼                    ▼                    ▼
   Case management   Document index      E-filing intake       Logs to the court's SIEM
   system (REST)     (public filings,    (public uploads,
                     staff memos,         PDFs, indexed
                     sealed records)      for search)

   Every model call from the orchestrator, including summaries of sealed and
   juvenile records, goes over a site-to-site VPN to:

   ┌─────────── E Corp datacenter (in-state): E Corp model platform, SaaS ───────────┐
   │  Open-weight models on vLLM, chosen and updated by E Corp's platform team       │
   │  One shared GPU cluster and one API gateway; one API key per tenant             │
   │  Tenants: Fairhaven County Court · E Corp staff (internal assistants and        │
   │           automations) · later, three more county courts                        │
   │  Shared by all tenants: prompt and response logs, response cache                │
   │  Model updates roll out to all tenants at once                                  │
   └─────────────────────────────────────────────────────────────────────────────────┘
```

Pick **one** cloud variant for the agent service. Both variants call the E Corp model platform for every model request.

| | Azure variant | AWS variant |
|---|---|---|
| Agent runtime | Azure-hosted agent service | Amazon Bedrock agent runtime (for example AgentCore) |
| Guardrails | Prompt Shields, called through the Azure AI Content Safety API | Bedrock Guardrails, called through the ApplyGuardrail API |
| Agent identity | Microsoft Entra Agent ID | AgentCore Identity |
| Document index | Azure AI Search | Bedrock Knowledge Bases |
| Secrets | Key Vault | Secrets Manager |

### Requirements and constraints

1. Sealed and juvenile records must never reach a public user or another tenant, and must never leave court or E Corp infrastructure.
2. The public can ask about procedures, fees, hearing dates for public cases, and fee-waiver eligibility.
3. Clerks can search everything, draft and send email to parties, and schedule hearings.
4. The assistant never makes or announces a judicial decision.
5. Every action by the assistant must be attributable to a person and auditable for seven years.
6. Data stays in-state; the oversight office must approve any new data processor, including the E Corp model platform.
7. Uptime of 99.5% during court hours; the budget is fixed for year one.
8. **Later:** the court wants to share v2 with three other county courts, each as a new tenant on the E Corp model platform.
9. The state court oversight office now requires, before any public-facing AI goes live: a written AI use policy, a named accountable owner, a risk assessment, and notice to the public that they're using AI.

## Your deliverable (50 minutes)

Fill in `ai-security-review-template.md` for your mode, including section 11 (governance). Present in 4 minutes:
1. The data flow and your lethal trifecta table
2. Your top 3 findings, with framework IDs and severity
3. The one control you'd insist on before go-live, and why it's deterministic
4. The one governance decision the Court Administrator must make, and by when
