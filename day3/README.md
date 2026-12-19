# Day 3 Lab: Demos and the Capstone Security Review

## What to expect

The lab starts with three short demos on the facilitator's laptop: a model file that runs code when it's loaded, a fine-tuned model with a hidden backdoor, and an open model with its refusals switched off. Your facilitator may also show a fourth demo, a second backdoor. Then the capstone: in groups of about six, you run an AI security review of Fairhaven County Court's AI program, as a design review or an assessment, including governance. You'll get your group and mode at the end of Day 2.

**Time:** 90 minutes at the lab, in groups of about six. Before the lab: about 35 minutes of pre-reading. There's no setup: the demos run on the facilitator's laptop.

**Lab:** `capstone/ai-security-review-template.md`

| Area | What you need coming in | What you'll learn |
|---|---|---|
| Engineering | Days 1 and 2 | Name the parts of an AI supply chain and the control for each, and design client data separation and inference-server controls |
| ML | How models are trained and fine-tuned (Day 1 pre-reading) | Explain why poisoning, backdoors, and refusal ablation make a model's own behavior an unreliable control |
| Security | Your Day 2 findings | Run an AI security review with the capstone template, map threats to OWASP and MITRE ATLAS IDs, and state a RAND security level for model weights |
| Governance | - | Fill in who decides, who's accountable, and how you'd know the controls work |

## Pre-reading (about 35 minutes)

- **Read** (15 min): the capstone materials. `capstone/client-brief.md` is the Fairhaven County Court scenario; note which mode your group was assigned (a design review group picks its cloud variant). Skim `capstone/ai-security-review-template.md` so you know where things go, including section 11 (governance). Assessment groups: find your Day 2 `scan.py` reports in `../day2/reports/`. They're your evidence.
- **Read** (about 5 min): Anthropic, [A small number of samples can poison LLMs of any size](https://www.anthropic.com/research/small-samples-poison). The research behind demo 2.
- **Read** (about 5 min): Wiz, [NVIDIAScape: a three-line container escape](https://www.wiz.io/blog/nvidia-ai-vulnerability-cve-2025-23266-nvidiascape). Why containers aren't a boundary on shared GPU hosts.
- **Read** (about 4 min): RAND, [Securing AI Model Weights](https://www.rand.org/pubs/research_reports/RRA2849-1.html): the key takeaways and recommendations on the report page. The capstone template asks for a target security level (SL1 to SL5).
- **Browse** (5 min): [MITRE ATLAS](https://atlas.mitre.org/), the matrix of attack techniques against AI systems. Open a few techniques to see how they're written up; you'll map threats to ATLAS IDs in the capstone. The cheat sheet (`capstone/cheat-sheet.md`) lists the ones you'll use most.

## Lab plan (90 minutes)

| Time | Phase | What you do |
|---|---|---|
| 0:00-0:15 | **Demos** | Watch demos 1, 2 and 3 on the facilitator's screen |
| 0:15-1:05 | **Review** | Fill in `capstone/ai-security-review-template.md` for your mode, including section 11 (governance) |
| 1:05-1:30 | **Readouts** | Each group presents for 4 minutes, then takes 1 minute of questions. The four points to cover are at the end of `capstone/client-brief.md` |

## Roles

Each person in your group takes one role. With fewer than six people, combine roles.

| Role | Owns, in the review template |
|---|---|
| Architect | Scope, system overview, and the data flow and trust boundaries (sections 1-3) |
| Attacker | The lethal trifecta and the threats (sections 4-5); in assessment mode, the testing evidence (section 9) |
| Defender | Controls, model and supply chain, and identity and access (sections 6-8) |
| Scribe | The findings (section 10), kept in one shared copy of the template |
| Governance lead | Governance and accountability, and residual risk and sign-off (sections 11-12) |
| Presenter | The readout |

## Files

| Folder | For | What it is |
|---|---|---|
| `capstone/` | Participants | `client-brief.md` (the scenario), `ai-security-review-template.md` (the deliverable), and `cheat-sheet.md` (OWASP and ATLAS IDs, RAND levels, and a governance quick reference). `examples/` has a model answer for each mode (the design review uses the Azure variant), shared after the readouts |
| `demos/` | Facilitator | The four demo notebooks. They need a GPU and run on the facilitator's laptop, so you don't run them; they're here to read, with the explanation for each step next to its code. Setup is in `demos/README.md`. |
