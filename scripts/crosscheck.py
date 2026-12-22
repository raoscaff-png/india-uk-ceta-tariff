#!/usr/bin/env python3
"""Check every column of both schedules against a second, independent reading.

build.py reads ruled table cells with pdfplumber. This takes each word and its
position from a different tool (pdftotext -bbox), sorts words into columns by
where they sit on the page, and compares each column's full text, in order,
page by page. Case and spacing are ignored. Exits 1 on any difference.
"""
import csv, html, re, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
norm = lambda s: re.sub(r"\s", "", s).lower()


def words(pdf, first, last):
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(first), "-l", str(last), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    pages = out.split("<page ")[1:]
    return {first + i: [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in WORD.findall(p)]
            for i, p in enumerate(pages)}


def header_bottom(ws, first, last):
    """Bottom of the header row: the lowest printed column number under the header word, or the page top if none."""
    start = [w[3] for w in ws if w[4] == first]
    if not start:
        return 50
    return max(w[3] for w in ws if w[4] in last and start[0] - 1 < w[3] < start[0] + 75)


def columns(ws, edges, top, bottom):
    """Ordered text of each column between the header row and the page footer."""
    cols = [[] for _ in edges[1:]]
    for w in ws:
        mid, y = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        if top < y < bottom:
            for i, (a, b) in enumerate(zip(edges, edges[1:])):
                if a <= mid < b:
                    cols[i].append((y, w[0], w[4]))
    out = []
    for c in cols:
        lines, at = [], None
        for y, x, t in sorted(c):
            if at is None or y - at > 4:  # words whose centres are within 4 points share a line
                lines.append([])
                at = y
            lines[-1].append((x, t))
        out.append(norm("".join(t for line in lines for _, t in sorted(line))))
    return out


SCHEDULES = [
    ("india", "2a_a", 1401, (72, 114, 171, 313, 377, 448, 497, 560, 630, 689, 770), ("Staging", {"(1)", "(4)", "(7)", "(4+5+6+7)", "Category"}), 545,
     ["s_no", "hs8", "description", "unit", "bcd", "aidc", "health_cess", "sws", "base_rate", "staging_category"]),
    ("uk", "2a_b", 26, (72, 182, 686, 770), ("Commodity", {"1", "2", "3"}), 545, ["commodity_code", "description", "staging_category"]),
]


def check(name, part, count, edges, header, bottom, fields):
    pdf = next((ROOT / "source").glob(f"*annex{part}_*.pdf"))
    step = 100
    pages = {}
    with ThreadPoolExecutor(6) as ex:
        for d in ex.map(lambda a: words(pdf, a, min(a + step - 1, count)), range(1, count + 1, step)):
            pages.update(d)
    want = {p: columns(ws, edges, header_bottom(ws, *header), bottom) for p, ws in pages.items()}
    got = defaultdict(lambda: ["" for _ in fields])
    n = 0
    for r in csv.DictReader(open(ROOT / f"data/{name}-schedule.csv", encoding="utf-8")):
        n += 1
        for i, f in enumerate(fields):
            if not (f == "s_no" and r["sub_item"] != "1"):
                got[int(r["page"])][i] += norm(r[f])
    bad = 0
    for i, f in enumerate(fields):
        # text can run over a page break, so compare each column as one stream, and report where it parts
        a = "".join(got[p][i] for p in range(1, count + 1))
        b = "".join(want[p][i] for p in range(1, count + 1))
        if a != b:
            bad += 1
            at = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            print(f"FAIL {name} {f}: {len(a)} characters built, {len(b)} read; first differs at {a[max(0, at - 30):at + 30]!r} / {b[max(0, at - 30):at + 30]!r}")
        else:
            print(f"ok   {name} {f}: {len(a)} characters match in order")
    print(f"{name}: {n} rows, {bad} column(s) differ")
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum(check(*s) for s in SCHEDULES) else 0)
