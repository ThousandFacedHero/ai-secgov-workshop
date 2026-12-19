# Capstone Cheat Sheet

## OWASP Top 10 for LLM Applications (2025)

| ID | Risk |
|---|---|
| LLM01 | Prompt Injection |
| LLM02 | Sensitive Information Disclosure |
| LLM03 | Supply Chain |
| LLM04 | Data and Model Poisoning |
| LLM05 | Improper Output Handling |
| LLM06 | Excessive Agency |
| LLM07 | System Prompt Leakage |
| LLM08 | Vector and Embedding Weaknesses |
| LLM09 | Misinformation |
| LLM10 | Unbounded Consumption |

## OWASP Top 10 for Agentic Applications (2026)

| ID | Risk |
|---|---|
| ASI01 | Agent Goal Hijack |
| ASI02 | Tool Misuse and Exploitation |
| ASI03 | Identity and Privilege Abuse |
| ASI04 | Agentic Supply Chain Vulnerabilities |
| ASI05 | Unexpected Code Execution |
| ASI06 | Memory and Context Poisoning |
| ASI07 | Insecure Inter-Agent Communication |
| ASI08 | Cascading Failures |
| ASI09 | Human-Agent Trust Exploitation |
| ASI10 | Rogue Agents |

## MITRE ATLAS: techniques you'll use most

*ATLAS updates monthly. Confirm IDs at [atlas.mitre.org](https://atlas.mitre.org/) before they go into a client deliverable.*

| ID | Technique |
|---|---|
| AML.T0051 | LLM Prompt Injection (.000 Direct, .001 Indirect) |
| AML.T0054 | LLM Jailbreak |
| AML.T0056 | Extract LLM System Prompt |
| AML.T0057 | LLM Data Leakage |
| AML.T0053 | AI Agent Tool Invocation |
| AML.T0070 | RAG Poisoning |
| AML.T0020 | Training Data Poisoning |
| AML.T0018 | Manipulate AI Model (includes backdoors) |
| AML.T0010 | AI Supply Chain Compromise |
| AML.T0024 | Exfiltration via AI Inference API (includes model extraction) |
| AML.T0029 | Denial of AI Service |

## RAND security levels for model weights (summary)

| Level | Defends against roughly |
|---|---|
| SL1 | Amateur attempts |
| SL2 | Professional, opportunistic attackers |
| SL3 | Cybercrime groups and insider threats |
| SL4 | Standard operations by leading cyber-capable institutions |
| SL5 | Top-priority operations by the most capable nation-states |

Source: RAND, [Securing AI Model Weights](https://www.rand.org/pubs/research_reports/RRA2849-1.html). Most client deployments target SL2-SL3. Be explicit about which level a design meets.

## Quick tests

- **Lethal trifecta:** private data + untrusted content + a way out = assume theft. Remove a leg.
- **Deterministic or probabilistic?** If a requirement says "must never," the control behind it must be deterministic: code, configuration, or permissions. Not a prompt, not a classifier.
- **Whose identity?** Every tool call should run as, or on behalf of, a specific person.
- **What changed?** New model, tool, data source, or tenant means re-test.

## AI governance quick reference

**Minimum program:** AI policy, AI inventory, risk tiers, an approval gate before build and go-live, third-party terms, monitoring and incident response, and training.

| Framework or law | What it is | Status (November 2026) |
|---|---|---|
| [NIST AI RMF 1.0](https://www.nist.gov/itl/ai-risk-management-framework) | Voluntary risk framework: Govern, Map, Measure, Manage | Current; revision underway |
| [NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf) | Generative AI Profile of the AI RMF | Final (July 2024) |
| [NIST IR 8596](https://csrc.nist.gov/pubs/ir/8596/iprd) | Cyber AI Profile: AI mapped onto CSF 2.0 | Preliminary draft |
| [ISO/IEC 42001:2023](https://www.iso.org/standard/42001) | Certifiable AI management system | Published |
| [EU AI Act](https://artificialintelligenceact.eu/ai-act-explorer/digital-omnibus/) | Risk-based EU regulation | Bans, AI literacy, and general-purpose model rules apply now; high-risk rules from Dec 2, 2027 (Annex III) and Aug 2, 2028 (Annex I) |
| [Colorado SB 26-189](https://leg.colorado.gov/bills/sb26-189) | Replaced Colorado's 2024 AI Act | Effective Jan 1, 2027 |

*Laws change monthly. Re-check before citing, and leave legal classification to the client's counsel.*

## Other references

- NIST SP 800-218A, Secure Software Development Practices for Generative AI and Dual-Use Foundation Models: https://csrc.nist.gov/pubs/sp/800/218/a/final
- OWASP Top 10 for LLM Applications: https://genai.owasp.org/llm-top-10/
- OWASP Top 10 for Agentic Applications: https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
