#!/usr/bin/env python3
"""Build the India and UK CETA tariff dataset from the official schedules.

Source: GOV.UK, Annex 2A of the Comprehensive Economic and Trade Agreement
between the UK and India (Open Government Licence v3.0). Reads the ruled table
cells with pdfplumber, pages shared between workers, and writes data/*.csv.
"""
import csv, hashlib, os, re, sys
from multiprocessing import Pool
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "source", ROOT / "data"
INDIA = SRC / "uk_india_ceta_annex2a_a_schedules_tariff_commitments_of_india.pdf"
UK = SRC / "uk_india_ceta_annex2a_b_schedules_tariff_commitments_of_united_kingdom.pdf"
WORKERS = min(8, os.cpu_count() or 1)

# Annex 2A, Section C, paragraph 2. Year 1 runs from entry into force (15 July 2026)
# to 31 December 2026, so year N starts on 1 January of 2025+N.
EIF, Y5, Y7, Y10 = "2026-07-15", "2030-01-01", "2032-01-01", "2035-01-01"
RULES = {
    "EIF": ("duty free", EIF, "C.2(a)"),
    "E5": ("duty free", Y5, "C.2(b)"),
    "E5 (Eif+5)": ("duty free", Y10, "C.2(c)"),
    "E7": ("duty free", Y7, "C.2(d)"),
    "E10": ("duty free", Y10, "C.2(e)"),
    "E10 (99%)": ("duty free if 99% or more platinum by weight", Y10, "C.2(f)"),
    "R0 to 2.5% end duty": ("2.5%", EIF, "C.2(g)"),
    "R0 to 5% end duty": ("5%", EIF, "C.2(h)"),
    "R0 to 50%": ("50% of base rate", EIF, "C.2(i)"),
    "R5 to 5% end duty": ("5%", Y5, "C.2(j)"),
    "R5 to 50%": ("50% of base rate", Y5, "C.2(k)"),
    "R5 to 75%": ("75% of base rate", Y5, "C.2(l)"),
    "R5 to 50% (Eif+5)": ("50% of base rate", Y10, "C.2(m)"),
    "R10 to 40%": ("40% of base rate", Y10, "C.2(n)"),
    "R10 to 50%": ("50% of base rate", Y10, "C.2(o)"),
    "R10 to 70% end duty": ("70%", Y10, "C.2(p)"),
    "75%, R10 to 40%": ("40%, after a cut to 75% on entry into force", Y10, "C.2(q)"),
    "110%, R10 to 75%, MIP 5": ("75%, after a cut to 110% on entry into force; minimum import price USD 5 per litre", Y10, "C.2(r)"),
    "110%, R10 to 75%, MIP 6": ("75%, after a cut to 110% on entry into force; minimum import price USD 6 per 750 ml", Y10, "C.2(s)"),
    "TRQ - ICE": ("tariff rate quota set out in Annex 2A", "", "C.2(t), C.4"),
    "TRQ - EV": ("tariff rate quota set out in Annex 2A", "", "C.2(t), C.5"),
    "TRQ - Trucks": ("tariff rate quota set out in Annex 2A", "", "C.2(t), C.6"),
    "Exclusion": ("excluded from any commitment", "", "C.2(u)"),
}
UK_RULES = {  # Section D, paragraph 1
    "A": ("duty free", EIF, "D.1(a)"),
    "TRQ": ("tariff rate quota set out in Annex 2A", "", "D.1(b), D.2"),
    "U": ("excluded from any commitment", "", "D.1(c)"),
}
key = lambda s: re.sub(r"\s", "", s).lower()
CANONICAL = {key(k): k for k in RULES}  # the schedule prints the same category with varying case and spacing
UNITS = {key(u): u for u in ("kg.", "u", "m2", "m3", "m", "pa", "l", "mt", "Tu", "c/k", "1000 KWh", "gi F/S kg.")}


def cells(job):
    path, pages = job
    out = []
    with pdfplumber.open(path) as pdf:
        for n in pages:
            for table in pdf.pages[n - 1].extract_tables():
                out += [(n, i, [re.sub(r"\s+", " ", c or "").strip() for c in row]) for i, row in enumerate(table)]
    return out


def read(path, count):
    with Pool(WORKERS) as pool:
        parts = pool.map(cells, [(path, range(1 + i, count + 1, WORKERS)) for i in range(WORKERS)])
    return sorted((x for part in parts for x in part), key=lambda x: x[:2])


def parse_india():
    names = ["s_no", "hs8", "description", "unit", "bcd", "aidc", "health_cess", "sws", "base_rate", "staging_category"]
    rows = []
    for page, _, v in read(INDIA, 1401):
        if v[0] == "S. No.":
            continue
        if not v[9]:  # a description carried over a page break
            if any(v[:2] + v[3:]):
                raise SystemExit(f"unparsed row on page {page}: {v}")
            rows[-1]["description"] += " " + v[2]
            continue
        r = dict(zip(names, v), page=page, sub_item=1)
        if not r["s_no"]:  # an unnumbered line under the same tariff code, with its own rates
            last = rows[-1]
            if r["hs8"] != last["hs8"]:
                raise SystemExit(f"sub-item on page {page} has a different code: {v}")
            r.update(s_no=last["s_no"], sub_item=last["sub_item"] + 1)
        rows.append(r)
    for r in rows:
        r["unit"] = UNITS[key(r["unit"])] if r["unit"] else ""
        r["staging_category"] = CANONICAL[key(r["staging_category"])]
        r["end_treatment"], r["end_date"], r["annex_2a_para"] = RULES[r["staging_category"]]
        r["source_doc"] = INDIA.name
    return rows


def parse_uk():
    rows = []
    for page, _, v in read(UK, 26):
        v = [c for c in v if c]
        if v and v[-1] in UK_RULES and len(v) == 3:
            end, when, para = UK_RULES[v[2]]
            rows.append({"commodity_code": v[0], "description": v[1], "staging_category": v[2], "end_treatment": end,
                         "end_date": when, "annex_2a_para": para, "source_doc": UK.name, "page": page})
        elif len(v) == 1 and rows:  # a description carried over a page break
            rows[-1]["description"] += " " + v[0]
        elif not ("Commodity code" in v or "(2022)" in v or v == ["1", "2", "3"]):
            raise SystemExit(f"unparsed UK row on page {page}: {v}")
    return rows


def write(name, fields, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    OUT.mkdir(exist_ok=True)
    india, uk = parse_india(), parse_uk()
    tail = ["end_treatment", "end_date", "annex_2a_para", "source_doc", "page"]
    write("india-schedule.csv", ["s_no", "sub_item", "hs8", "description", "unit", "bcd", "aidc", "health_cess", "sws",
                                 "base_rate", "staging_category", *tail], india)
    write("uk-schedule.csv", ["commodity_code", "description", "staging_category", *tail], uk)
    with open(OUT / "source-files.sha256", "w") as fh:
        for p in sorted(SRC.glob("*.pdf")):
            fh.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  source/{p.name}\n")
    print(f"India rows {len(india)}; UK rows {len(uk)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
