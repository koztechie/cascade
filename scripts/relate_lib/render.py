"""Output rendering for query results (moved verbatim from relate_compat)."""
import csv
import json
import sys


def _text(value):
    return "" if value is None else str(value)


def _markdown_cell(value):
    # A value containing `|` or a newline would otherwise break the table row.
    return _text(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render(rows, cols, mode):
    if mode == "json":
        print(json.dumps(rows, ensure_ascii=False, default=str))
        return
    if mode == "csv":
        # csv.writer owns the quoting; joining with "," produced columns that
        # shifted for any value containing a comma, quote or newline.
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(cols)
        for r in rows:
            writer.writerow([r.get(c) for c in cols])
        return
    if mode == "markdown":
        print("| " + " | ".join(_markdown_cell(c) for c in cols) + " |")
        print("| " + " | ".join("---" for _ in cols) + " |")
        for r in rows:
            print("| " + " | ".join(_markdown_cell(r.get(c)) for c in cols) + " |")
        return
    if not rows:
        print("(no rows)")
        return
    cells = [[("" if r.get(c) is None else str(r.get(c))) for c in cols]
             for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in cells))
              for i, c in enumerate(cols)]
    print(" | ".join(c.ljust(widths[i]) for i, c in enumerate(cols)))
    print("-+-".join("-" * w for w in widths))
    for row in cells:
        print(" | ".join(v.ljust(widths[i]) for i, v in enumerate(row)))
