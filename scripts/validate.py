#!/usr/bin/env python3
"""Validate data/*.csv. Exits 1 on any failure. Standard library only.

The contract is pinned here, not read from the data: the line counts, and the
categories, outcomes and dates that Annex 2A, Sections C and D define.
"""
import csv, hashlib, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
LINES, ROWS, UK_ROWS, PAGES = 12090, 12540, 246, 1401
DAY1, Y5, Y7, Y10 = "2026-07-15", "2030-01-01", "2032-01-01", "2035-01-01"
END = {  # category: (how the outcome starts, date)
    "EIF": ("duty free", DAY1), "E5": ("duty free", Y5), "E5 (Eif+5)": ("duty free", Y10), "E7": ("duty free", Y7),
    "E10": ("duty free", Y10), "E10 (99%)": ("duty free if 99%", Y10), "R0 to 2.5% end duty": ("2.5%", DAY1),
    "R0 to 5% end duty": ("5%", DAY1), "R0 to 50%": ("50% of base rate", DAY1), "R5 to 5% end duty": ("5%", Y5),
    "R5 to 50%": ("50% of base rate", Y5), "R5 to 75%": ("75% of base rate", Y5),
    "R5 to 50% (Eif+5)": ("50% of base rate", Y10), "R10 to 40%": ("40% of base rate", Y10),
    "R10 to 50%": ("50% of base rate", Y10), "R10 to 70% end duty": ("70%", Y10), "75%, R10 to 40%": ("40%,", Y10),
    "110%, R10 to 75%, MIP 5": ("75%, after a cut to 110% on entry into force; minimum import price USD 5 ", Y10),
    "110%, R10 to 75%, MIP 6": ("75%, after a cut to 110% on entry into force; minimum import price USD 6 ", Y10),
    "TRQ - ICE": ("tariff rate quota", ""), "TRQ - EV": ("tariff rate quota", ""), "TRQ - Trucks": ("tariff rate quota", ""),
    "Exclusion": ("excluded", ""),
}
UK_END = {"A": ("duty free", DAY1), "TRQ": ("tariff rate quota", ""), "U": ("excluded", "")}
UNITS = {"kg.", "u", "m2", "m3", "m", "pa", "l", "mt", "Tu", "c/k", "1000 KWh", "gi F/S kg.", ""}
NUM = re.compile(r"^\d+(\.\d+)?$")
DUTY = re.compile(r"(which ?ever is|whicheve ris) (higher|highest|lower)$|^R[se]\.? ?[\d.]+ [Pp]er (kg|tonne|1000 KWh)$")
SWS = re.compile(r"^\d+(\.\d+)?%?( of applicable MFN rate)?$|^\d+ paise per tonne$")
# three rows the schedule itself prints irregularly: a split rate, a dated rate, two empty cells
SPECIAL = {(436, 1): "44/40", (11006, 1): "44", (11169, 2): "11.0"}
# tariff codes that Annex 2A lists for each quota and for the minimum import price
LISTED = {
    "TRQ - ICE": "87032110 87032191 87032199 87032210 87032291 87032299 87032310 87032391 87032399 87032410 87032491 "
                 "87032499 87033110 87033191 87033199 87033210 87033291 87033299 87033310 87033391 87033399",
    "TRQ - EV": "87034010 87034030 87034090 87035010 87035030 87035090 87036010 87036030 87036090 87037010 87037030 "
                "87037090 87038010 87038030 87038090 87039000",
    "TRQ - Trucks": "87041010 87042100 87042200 87042300 87043100 87043200",
    "MIP": "22060000 22071011 22071019 22071090 22082011 22082019 22082091 22082099 22083011 22083091 22084011 22084012 "
           "22084091 22084092 22085012 22085092 22086000 22087011 22087012 22087091 22087092 22089011 22089012 22089019 "
           "22089091 22089092 22089099",
}
fails = []
load = lambda n: list(csv.DictReader(open(ROOT / f"data/{n}-schedule.csv", encoding="utf-8")))


def outcome(where, r, table):
    want = table.get(r["staging_category"])
    if want is None:
        fails.append(f"{where}: category {r['staging_category']!r} is not defined in Annex 2A")
    elif not r["end_treatment"].startswith(want[0]) or r["end_date"] != want[1]:
        fails.append(f"{where}: outcome does not match category {r['staging_category']}")
    if not r["description"]:
        fails.append(f"{where}: empty description")
    if not r["source_doc"]:
        fails.append(f"{where}: missing source_doc")


india = load("india")
if len(india) != ROWS:
    fails.append(f"India: {len(india)} rows, expected {ROWS}")
prev, code, page = (0, 0), "", 1
for r in india:
    at = (int(r["s_no"]), int(r["sub_item"]))
    where = f"India s_no {at[0]}.{at[1]}"
    if at not in ((prev[0] + 1, 1), (prev[0], prev[1] + 1)):
        fails.append(f"{where}: out of sequence after {prev[0]}.{prev[1]}")
    if not re.fullmatch(r"\d{8}", r["hs8"]):
        fails.append(f"{where}: HS code {r['hs8']!r} is not 8 digits")
    elif at[1] > 1 and r["hs8"] != code:
        fails.append(f"{where}: sub-item code {r['hs8']} differs from its line's {code}")
    elif at[1] == 1 and r["hs8"] <= code:
        fails.append(f"{where}: HS code {r['hs8']} out of order after {code}")
    outcome(where, r, END)
    if r["unit"] not in UNITS:
        fails.append(f"{where}: unit {r['unit']!r} not recognised")
    parts = [r[k] for k in ("bcd", "aidc", "health_cess", "sws")]
    if all(NUM.match(x) for x in (*parts, r["base_rate"])):
        if abs(sum(map(float, parts)) - float(r["base_rate"])) > 0.051:
            fails.append(f"{where}: base rate {r['base_rate']} is not the sum of {'+'.join(parts)}")
    else:
        for k in ("bcd", "base_rate"):
            if not NUM.match(r[k]) and not DUTY.search(r[k]) and at not in SPECIAL:
                fails.append(f"{where}: {k} {r[k]!r} is neither a number nor a complete duty")
        for k in ("aidc", "health_cess"):
            if not NUM.match(r[k]) and at not in SPECIAL:
                fails.append(f"{where}: {k} {r[k]!r} is not a number")
        if at in SPECIAL:
            if r["base_rate"] != SPECIAL[at]:
                fails.append(f"{where}: base rate {r['base_rate']!r}, expected {SPECIAL[at]!r}")
        elif not SWS.match(r["sws"]):
            fails.append(f"{where}: sws {r['sws']!r} not recognised")
    if not page <= int(r["page"]) <= PAGES:
        fails.append(f"{where}: page {r['page']} out of range or order")
    prev, code, page = at, r["hs8"], int(r["page"])
if prev[0] != LINES:
    fails.append(f"India: ends at line {prev[0]}, expected {LINES}")
for name, codes in LISTED.items():
    got = {r["hs8"] for r in india if (name in r["staging_category"])}
    if got != set(codes.split()):
        fails.append(f"India: codes under {name} differ from the Annex 2A list: {sorted(got ^ set(codes.split()))[:5]}")

uk = load("uk")
if len(uk) != UK_ROWS:
    fails.append(f"UK: {len(uk)} rows, expected {UK_ROWS}")
seen = set()
for r in uk:
    c = r["commodity_code"]
    if not re.fullmatch(r"\d{2}|\d{4}(\.\d{2}){0,2}", c):
        fails.append(f"UK {c!r}: not a commodity code")
    if c in seen:
        fails.append(f"UK {c}: duplicate")
    seen.add(c)
    outcome(f"UK {c}", r, UK_END)
gone = {f"{i:02d}" for i in range(1, 98) if i != 77} - {c[:2] for c in seen}
if gone:
    fails.append(f"UK: chapters missing {sorted(gone)}")

for line in open(ROOT / "data/source-files.sha256"):
    digest, name = line.split()
    p = ROOT / name
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        fails.append(f"source file {name} missing or changed since build")
for f in fails[:40]:
    print("FAIL", f)
print(f"{len(fails)} failure(s); India rows {len(india)}, UK rows {len(uk)}")
sys.exit(1 if fails else 0)
