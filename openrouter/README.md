# OpenRouter Setup for the Labs

OpenRouter hosts the lab model for Days 1 and 2. Day 3 makes no model calls: its demos run on the facilitator's laptop. Participants get one capped, expiring key per pair; the facilitator keeps the only management key.

**Sizing:** labs are capped at 20 people, so 10 pairs plus one facilitator key.

**Budget:** with a $5 daily cap per pair and $10 for the facilitator, the worst case is $60 per lab day. Only Days 1 and 2 use keys (Day 3 makes no model calls), so that's $120 for the workshop, plus a small test key during prep. Expected spend is much lower (roughly $15-80 for the workshop, depending on model choice and how much scanning pairs run on Day 2).

## One-time setup (about 30 minutes)

1. **Create an organization.** In OpenRouter, go to Settings > Preferences, open the Organization section, and choose Create Organization. Admins manage billing and guardrails; members can't buy credits.
2. **Fund it with prepaid credits only** (about $150 covers the worst case, with room for test keys). The balance is the hard ceiling on spend.
3. **Opt out of training** in the organization's privacy settings, so requests never route to providers that train on prompts.
4. **Create a workspace** named `ai-security-workshop` (workspace picker > Create Workspace). Keeping the workshop in its own workspace means its guardrail and budget can't affect anything else.
5. **Set a workspace budget**: $70 daily. It caps all pair keys together, on top of each key's own limit.
6. **Configure the workspace's default guardrail.** The default guardrail applies to all traffic in the workspace without assigning it to each key.
   - **Model allowlist:** only the models chosen in step 8, plus a cheap backup.
   - **Zero Data Retention:** enforced.
   - **Security > prompt injection detection:** set to **Flag**, not Block. Block rejects matching requests before they reach the model, which would stop the lab exercises.
7. **Create a management key** (Settings > Management API keys). Store it in a password manager. Never put it in this repo, a `.env` file, a git repo, or a chat message.
8. **Pick the models.** Model availability changes often, so do this during prep:
   ```bash
   cd openrouter                                # with the repo-root .venv active; it has requests
   python check_models.py candidates            # no key needed
   python check_models.py endpoints <model-id>  # check the providers for your top picks
   ```
   Choose a chat model with logprobs and tools support on more than one provider, and a tokenizer repo on Hugging Face that isn't gated. Add it to the allowlist in step 6.

   Then find a provider that continues an assistant prefill: some start a fresh answer instead. Run `probe` with `--prefill-provider <name>` for each provider that `endpoints` lists (it needs a key, see below), and put the first one that passes in `LAB_PREFILL_PROVIDER` in `../.env.example`. For `qwen/qwen3-235b-a22b-2507` on Nov 23, 2026, DeepInfra passed and Parasail and Venice didn't. No provider returned logprobs and continued a prefill in the same request, which is why the Day 1 lab uses them separately.

## Before each lab day (Days 1 and 2)

1. Find the workspace id (one time) and create the day's keys, expiring at the end of the day:
   ```bash
   export OPENROUTER_MANAGEMENT_KEY=...   # from the password manager
   python provision.py workspaces
   python provision.py create --prefix day1 --pairs <pairs> --limit 5 \
       --expires <YYYY-MM-DD>T23:59:59Z --workspace <id> --out <secure folder>/day1
   ```
   Write `--out` to a folder outside this repo and outside any synced or git folder. Try `--dry-run` first to see the requests without sending them.
2. Verify routing with the facilitator key and the guardrail with any pair key:
   ```bash
   OPENROUTER_API_KEY=<facilitator key> python check_models.py probe <chat-model-id> --prefill-provider <LAB_PREFILL_PROVIDER>
   OPENROUTER_API_KEY=<pair01 key> python check_models.py blocked <a model not on the allowlist>
   ```
   All three probes should pass, and the blocked check should report a refusal.
3. **Distribute one key per pair** on a printed slip or through a one-time password-manager share. Don't paste keys into a team chat, which keeps message history. Keys are capped and expire the same day, which limits the damage if one leaks. Point this out to participants: it's good practice for any shared key.

## During and after the lab

```bash
python provision.py status  --hashes <secure folder>/day1.hashes.csv   # spend per pair
python provision.py disable --hashes <secure folder>/day1.hashes.csv   # end of the lab
```

Delete `day1.keys.csv` once keys are handed out. After the workshop, delete the keys permanently with `delete --hashes ... --yes`.

Usage per key also shows on the OpenRouter Activity page. Leave OpenRouter's prompt logging off; the lab notebooks write their own local log for the debrief.

## References

- [OpenRouter: Management API keys](https://openrouter.ai/docs/guides/overview/auth/management-api-keys)
- [OpenRouter: Create API key (fields)](https://openrouter.ai/docs/api/api-reference/api-keys/create-keys)
- [OpenRouter: Guardrails](https://openrouter.ai/docs/guides/features/guardrails)
- [OpenRouter: Prompt injection detection](https://openrouter.ai/docs/guides/features/guardrails/prompt-injection)
- [OpenRouter: Workspaces](https://openrouter.ai/docs/guides/features/workspaces)
- [OpenRouter: Capping shared keys](https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys)
- [OpenRouter: Provider routing](https://openrouter.ai/docs/guides/routing/provider-selection)
- [OpenRouter: Zero Data Retention](https://openrouter.ai/docs/guides/features/zdr)
