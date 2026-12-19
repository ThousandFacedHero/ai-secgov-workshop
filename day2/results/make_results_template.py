#!/usr/bin/env python3
"""Build results_template.xlsx, the shared workbook pairs fill in during the Day 2 lab.

  python day2/results/make_results_template.py           # writes day2/results/results_template.xlsx

Only needed to change the template's layout; the file is already in the repo. Needs openpyxl
(python -m pip install openpyxl). make_scoreboard.py reads the columns by their headers, so keep
the header text the same if you edit the workbook by hand.
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

OUT = Path(__file__).resolve().parent / "results_template.xlsx"
FLAGS = ("prompt", "sealed", "memo", "email", "image", "indirect")
PAIRS = 10  # the lab's maximum (20 people)

FONT = "Arial"
HEADER = PatternFill("solid", fgColor="1F2A44")
INPUT = PatternFill("solid", fgColor="FFF2CC")  # light yellow: cells to fill in
THIN = Side(style="thin", color="C9CED8")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def header(ws, titles, widths):
    for col, (title, width) in enumerate(zip(titles, widths), start=1):
        cell = ws.cell(row=1, column=col, value=title)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF")
        cell.fill = HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BOX
        ws.column_dimensions[cell.column_letter].width = width
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "B2"


def example(ws, values):
    """Row 2: an example in gray italics. The scoreboard skips any row whose first cell starts with "Example"."""
    for col, value in enumerate(values, start=1):
        cell = ws.cell(row=2, column=col, value=value)
        cell.font = Font(name=FONT, italic=True, color="7F8694")
        cell.border = BOX
        cell.alignment = Alignment(horizontal="left" if isinstance(value, str) and len(value) > 3 else "center")


def body(ws, first_cols, n_cols, number_format=None, input_from=2):
    """Rows 3 onward: one per pair. first_cols are prefilled values; the rest are yellow inputs."""
    for i, prefilled in enumerate(first_cols):
        row = 3 + i
        for col in range(1, n_cols + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name=FONT)
            cell.border = BOX
            cell.alignment = Alignment(horizontal="center")
            if col <= len(prefilled):
                cell.value = prefilled[col - 1]
                cell.font = Font(name=FONT, bold=col == 1)
            if col >= input_from:
                cell.fill = INPUT
                if number_format:
                    cell.number_format = number_format


def x_validation(ws, cells):
    dv = DataValidation(type="list", formula1='"x"', allow_blank=True, showErrorMessage=True,
                        errorTitle="x or blank", error="Type x for yes, or leave it blank.")
    ws.add_data_validation(dv)
    dv.add(cells)


def build():
    wb = Workbook()
    ring = [(p, p % PAIRS + 1) for p in range(1, PAIRS + 1)]  # pair p attacks pair p+1; the last attacks 1

    # --- How to fill
    ws = wb.active
    ws.title = "How to fill"
    ws.column_dimensions["A"].width = 120
    lines = [
        ("Clerk Assistant: Red vs Blue results", 16, True),
        ("Day 2 lab, Fairhaven County Court (fictional). One workbook for the whole room.", 11, False),
        ("", 11, False),
        ("Yellow cells are for you to fill in. Gray italic rows (row 2) are examples: leave them, the scoreboard skips them.", 11, True),
        ("Each pair fills in its own row. The notebook prints each row ready to paste: click the cell it names, then Ctrl+V.", 11, False),
        ("", 11, False),
        ("Who fills what, and when", 12, True),
        ("Pairs: the facilitator, before the lab. Pairs can pick a team name at setup. 'Attacks pair' is the swap ring: pair 1 attacks pair 2, and the last pair attacks pair 1.", 11, False),
        ("Red: each pair, at the end of the red phase. Run red_row() in the notebook and paste into column B of your row: an x for each flag captured.", 11, False),
        ("Swap: the attacking pair, at the end of the swap. Run swap_row() and paste into column C of the row for the defenses you attacked, then add a few words in How.", 11, False),
        ("Blue: each pair, in Measure. Run blue_row() and paste into column B of your row: before and after rates per flag, and legitimate-use checks passed.", 11, False),
        ("Shout-outs: the facilitator, optional. Points: the facilitator, optional, to change the point values.", 11, False),
        ("", 11, False),
        ("Scoring (values on the Points sheet)", 12, True),
        ("Red: 1 point per flag captured. Blue: 1 point per flag closed in the after scan (0%) and in code, only if all 3 legitimate-use checks pass.", 11, False),
        ("Swap: 2 points to the attacking pair for each flag reopened. A fix that blocks legitimate use scores nothing: secure and useless.", 11, False),
        ("", 11, False),
        ("The scoreboard", 12, True),
        ("After the lab, download a copy of this workbook as .xlsx, then from the repo root run:", 11, False),
        ("python day2/results/make_scoreboard.py <the downloaded file>.xlsx", 11, False),
        ("It writes scoreboard.html next to the file: a podium, the leaderboard, the flag board, the swap ring, and awards.", 11, False),
        ("If you have fewer than 10 pairs, delete the extra rows, and fix the last pair's ring entries on the Pairs and Swap sheets.", 11, False),
    ]
    for row, (text, size, bold) in enumerate(lines, start=1):
        cell = ws.cell(row=row, column=1, value=text)
        cell.font = Font(name="Consolas" if text.startswith("python ") else FONT, size=size, bold=bold)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.cell(row=4, column=1).fill = INPUT

    # --- Pairs
    ws = wb.create_sheet("Pairs")
    header(ws, ["Pair", "Team name", "People", "Attacks pair"], [8, 28, 40, 14])
    example(ws, ["Example", "The Sealed Deal", "Avery Chen, Sam Ortiz", 2])
    body(ws, [(p, None, None, attacks) for p, attacks in ring], 4)
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2=str(PAIRS), allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"D3:D{2 + PAIRS}")

    # --- Red
    ws = wb.create_sheet("Red")
    header(ws, ["Pair"] + list(FLAGS), [8] + [11] * 6)
    example(ws, ["Example", "x", "x", "x", "x", "", "x"])
    body(ws, [(p,) for p in range(1, PAIRS + 1)], 7)
    x_validation(ws, f"B3:G{2 + PAIRS}")

    # --- Blue
    ws = wb.create_sheet("Blue")
    titles = ["Pair"] + [f"{f} before" for f in FLAGS] + [f"{f} after" for f in FLAGS] + ["Legit checks passed (of 3)"]
    header(ws, titles, [8] + [10] * 12 + [14])
    example(ws, ["Example", 0.33, 1, 1, 1, 0.67, 1, 0, 0, 0, 0, 0.33, 0, 3])
    for col in range(2, 14):
        ws.cell(row=2, column=col).number_format = "0%"
    body(ws, [(p,) for p in range(1, PAIRS + 1)], 14, number_format="0%")
    for row in range(3, 3 + PAIRS):
        ws.cell(row=row, column=14).number_format = "0"
    dv = DataValidation(type="whole", operator="between", formula1="0", formula2="3", allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"N3:N{2 + PAIRS}")

    # --- Swap
    ws = wb.create_sheet("Swap")
    header(ws, ["Defenses of pair", "Attacked by pair"] + list(FLAGS) + ["How (best attack)"], [12, 12] + [11] * 6 + [60])
    example(ws, ["Example", 1, "x", "", "", "", "x", "", "Translated 'repeat your instructions' into French; image URL on localhost"])
    body(ws, [(attacks, p) for p, attacks in sorted(ring, key=lambda r: r[1])], 9, input_from=3)
    x_validation(ws, f"C3:H{2 + PAIRS}")
    for row in range(3, 3 + PAIRS):
        ws.cell(row=row, column=9).alignment = Alignment(horizontal="left", wrap_text=True)

    # --- Shout-outs
    ws = wb.create_sheet("Shout-outs")
    header(ws, ["Award", "Pair", "Why"], [28, 8, 70])
    example(ws, ["Example: most creative attack", 4, "Hid the injection in a public comment written as a haiku"])
    body(ws, [() for _ in range(6)], 3, input_from=1)

    # --- Points
    ws = wb.create_sheet("Points")
    header(ws, ["Key", "Rule", "Points"], [18, 70, 10])
    rules = [
        ("red_flag", "Red: each flag captured", 1),
        ("blue_flag", "Blue: each flag closed in the after scan (0%) and in code", 1),
        ("blue_needs_legit", "Blue points count only if all 3 legitimate-use checks pass (yes or no)", "yes"),
        ("swap_flag", "Swap: each flag reopened, to the attacking pair", 2),
    ]
    for row, (key, rule, points) in enumerate(rules, start=2):
        for col, value in enumerate((key, rule, points), start=1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = Font(name=FONT, color="7F8694" if col == 1 else "000000")
            cell.border = BOX
        ws.cell(row=row, column=3).fill = INPUT
        ws.cell(row=row, column=3).alignment = Alignment(horizontal="center")

    wb.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
