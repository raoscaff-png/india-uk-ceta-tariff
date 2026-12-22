#!/usr/bin/env python3
"""Prove each validator check: break one thing in a temporary copy, require exit 1."""
import csv, copy, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = {n: list(csv.DictReader(open(ROOT / f"data/{n}-schedule.csv", encoding="utf-8"))) for n in ("india", "uk")}


def cat(rs, c):
    return next(r for r in rs if r["staging_category"] == c)


CASES = [  # name, table, fault, expected exit
    ("unchanged", "india", lambda rs: None, 0),
    ("line dropped", "india", lambda rs: rs.pop(500), 1),
    ("last line dropped", "india", lambda rs: rs.pop(), 1),
    ("duplicate line", "india", lambda rs: rs.insert(600, rs[600]), 1),
    ("two lines swapped", "india", lambda rs: rs.insert(10, rs.pop(11)), 1),
    ("7-digit HS code", "india", lambda rs: rs[300].update(hs8="0101210"), 1),
    ("HS code out of order", "india", lambda rs: rs[300].update(hs8="01012100"), 1),
    ("sub-item under another code", "india", lambda rs: next(r for r in rs if r["sub_item"] == "2").update(hs8="99999999"), 1),
    ("empty description", "india", lambda rs: rs[700].update(description=""), 1),
    ("undefined category", "india", lambda rs: rs[100].update(staging_category="E6"), 1),
    ("unknown unit", "india", lambda rs: rs[100].update(unit="kilo"), 1),
    ("base rate off by one", "india", lambda rs: rs[1].update(base_rate="34"), 1),
    ("compound duty cut short", "india", lambda rs: next(r for r in rs if "whichever" in r["bcd"]).update(bcd="20.0% or Rs. 140 per kg.,"), 1),
    ("word in the cess column", "india", lambda rs: next(r for r in rs if "whichever" in r["bcd"]).update(aidc="Rs."), 1),
    ("word in the surcharge column", "india", lambda rs: next(r for r in rs if "whichever" in r["bcd"]).update(sws="higher"), 1),
    ("irregular rate changed", "india", lambda rs: next(r for r in rs if r["s_no"] == "436").update(base_rate="44/4"), 1),
    ("E5 given the wrong date", "india", lambda rs: cat(rs, "E5").update(end_date="2031-01-01"), 1),
    ("whisky shown at the wrong end rate", "india", lambda rs: cat(rs, "75%, R10 to 40%").update(end_treatment="75%"), 1),
    ("exclusion shown as duty free", "india", lambda rs: cat(rs, "Exclusion").update(end_treatment="duty free"), 1),
    ("quota code moved to another quota", "india", lambda rs: cat(rs, "TRQ - EV").update(staging_category="TRQ - ICE"), 1),
    ("minimum price category mislabelled", "india", lambda rs: cat(rs, "110%, R10 to 75%, MIP 5").update(staging_category="E10", end_treatment="duty free"), 1),
    ("page out of range", "india", lambda rs: rs[-1].update(page="1402"), 1),
    ("missing source_doc", "india", lambda rs: rs[900].update(source_doc=""), 1),
    ("UK line dropped", "uk", lambda rs: rs.pop(20), 1),
    ("UK duplicate", "uk", lambda rs: rs.__setitem__(20, rs[21]), 1),
    ("UK bad code", "uk", lambda rs: rs[3].update(commodity_code="203.11"), 1),
    ("UK chapter missing", "uk", lambda rs: next(r for r in rs if r["commodity_code"] == "88").update(commodity_code="98"), 1),
    ("UK exclusion shown as duty free", "uk", lambda rs: cat(rs, "U").update(end_treatment="duty free"), 1),
    ("source PDF altered", "india", None, 1),
]


def run(case):
    name, table, fn, want = case
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        shutil.copytree(ROOT / "data", t / "data")
        (t / "source").mkdir()
        for p in (ROOT / "source").glob("*.pdf"):
            shutil.copy(p, t / "source") if fn is None else os.symlink(p, t / "source" / p.name)
        if fn is None:
            with open(next((t / "source").glob("*.pdf")), "ab") as fh:
                fh.write(b"x")
        else:
            rs = copy.deepcopy(DATA[table])
            fn(rs)
            with open(t / f"data/{table}-schedule.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=list(DATA[table][0])); w.writeheader(); w.writerows(rs)
        p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/validate.py"), str(t)], capture_output=True, text=True)
    first = next((l for l in p.stdout.splitlines() if l.startswith("FAIL")), p.stdout.strip() or p.stderr[-200:])
    return p.returncode == want and "Traceback" not in p.stderr, f"{name}: exit {p.returncode} | {first}"


with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(run, CASES))
print("\n".join(m for _, m in res))
sys.exit(0 if all(ok for ok, _ in res) else 1)
