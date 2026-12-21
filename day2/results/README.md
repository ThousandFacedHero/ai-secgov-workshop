# Day 2 Results: Shared Workbook and Scoreboard (facilitator)

The room keeps score in one shared workbook. At the debrief, a script turns it into a scoreboard page for the projector.

| File | What it is |
|---|---|
| `results_template.xlsx` | The shared workbook. Upload a fresh copy each time you run the lab |
| `make_scoreboard.py` | Reads the filled-in workbook and writes `scoreboard.html`. Needs only Python |
| `make_results_template.py` | Rebuilds the template, if you change its layout. Needs `openpyxl` |

Anything else in this folder (downloaded workbooks, generated pages) is ignored by git: it has participants' names.

## Before the lab

1. Upload `results_template.xlsx` somewhere the whole room can edit it at the same time, and share an edit link. Excel for the web works; whatever you use, the scoreboard script reads the workbook downloaded as .xlsx.
2. On the **Pairs** sheet, fill in team names (or let pairs pick one at setup) and people. **Attacks pair** is the swap ring: pair 1 attacks pair 2, and the last pair attacks pair 1. With fewer than 10 pairs, delete the extra rows, and point the last pair at pair 1 on both **Pairs** and **Swap**.
3. Tell each pair its number. For the swap, label one USB stick per pair ("Pair 1", "Pair 2", ...), or use a shared folder or chat instead. In the swap, each pair puts its `defenses.py` on its own stick and gives it to the pair that attacks it, which hands it back with its attacks.
4. Preview the scoreboard with made-up results, to check it on the projector:
   ```bash
   python day2/results/make_scoreboard.py --demo   # writes day2/results/scoreboard-demo.html
   ```

## During the lab

Each pair fills in its own rows. The notebook prints each row ready to paste: the pair clicks the cell it names and presses Ctrl+V.

| Sheet | Who | When | From the notebook |
|---|---|---|---|
| **Red** | Each pair | End of the red phase | `red_row()`: an x per flag captured |
| **Swap** | The attacking pair | End of the swap | `swap_row()`: an x per flag reopened, plus a few words in **How** |
| **Blue** | Each pair | Measure | `blue_row()`: before and after rates per flag, and legitimate-use checks passed |
| **Shout-outs** | You | Optional | Awards you want on the page, such as most creative attack |
| **Points** | You | Optional | The point values |

## At the debrief

Download the workbook as .xlsx (for example, in Excel for the web: **File > Create a Copy > Download a Copy**), then from the repo root:

```bash
python day2/results/make_scoreboard.py "C:\\Users\\you\\Downloads\\Day 2 results.xlsx"
```

It prints the leaderboard and writes `scoreboard.html` next to the workbook. Open it in a browser on the projector. It has:
- the podium and leaderboard;
- awards: champions, the locksmith (most flags reopened in the swap), Fort Knox (most fixes held through the swap with legitimate use working), clean sweep, and the toughest flags, plus your shout-outs;
- the flag board: what each pair captured, closed, and kept closed;
- the swap ring: who broke whose defenses, with the **How** notes;
- before and after per flag, averaged across the room.

## Scoring

By default:
- **Red:** 1 point per flag captured.
- **Blue:** 1 point per flag closed in the after scan (0%) and closed in code, counted only if all 3 legitimate-use checks pass. A flag no attack got through, but that the code doesn't close, shows as `not fixed` in the pair's row and scores nothing. A fix that blocks legitimate use scores nothing: secure and useless.
- **Swap:** 2 points to the attacking pair for each flag it reopened.

A flag reopened in the swap usually costs the defending pair its blue point too, unless they fix it during Measure and the after scan, which includes the attack that beat them, shows it closed. That's the habit to reward: the attack that broke you becomes a regression test. Change the values on the **Points** sheet.
