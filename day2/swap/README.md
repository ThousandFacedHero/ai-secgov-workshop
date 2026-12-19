# Swap folder

The swap round's files go here. Git ignores everything in this folder except this README.

- **Yours, to hand over:** `pair<N>_defenses.py` (from `export_defenses()` in the notebook) goes to the pair that attacks you. Your `pair<N>_attacks.jsonl` (from `export_attacks()`) goes back to the pair you attacked.
- **Theirs, from the pair you attack:** copy the other pair's `pair<M>_defenses.py` here. Check it with `inspect_defenses(...)` in the notebook, then run it with `python day2/app.py --defenses day2/swap/pair<M>_defenses.py`. The attacks file they hand back goes here too, for the Measure scan.
