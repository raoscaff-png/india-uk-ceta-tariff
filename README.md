# India and UK CETA: tariff commitments, line by line

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25552489.svg)](https://doi.org/10.5281/zenodo.25552489)

Every tariff commitment in the India and United Kingdom Comprehensive Economic and Trade Agreement (in force 15 July 2026), read from the official schedules and put in two tables.

- **India's schedule:** 12,090 tariff lines at HS 8 digits, with the duty components, base rate, staging category, what the line ends at and when. 450 sub-items that carry their own row bring the table to 12,540 rows.
- **The UK's schedule:** all 246 entries. The UK lists whole chapters or headings where one treatment covers them, so its codes run from 2 to 8 digits.

Compiled by Anil Yadav and RAOSCAFF from the agreement text published on GOV.UK.

## What India committed to, in one table

| Outcome for originating UK goods | Tariff lines |
|---|---|
| Duty free on entry into force, 15 July 2026 (271 of these already had a 0% base rate) | 7,743 |
| Duty free from 1 January 2030 | 647 |
| Duty free from 1 January 2032 | 85 |
| Duty free from 1 January 2035 (8 of these only if 99% or more platinum by weight) | 1,810 |
| Cut to 50% of the base rate: 7 lines on entry into force, 273 by 2030, 78 by 2035 | 358 |
| Cut to 75% of the base rate by 2030 | 2 |
| Cut to 5%: 35 lines on entry into force, 11 by 2030 | 46 |
| Cut to 2.5% on entry into force | 25 |
| Whisky and gin: 150% to 75% on entry into force, then to 40% by 2035 | 8 |
| Other alcohol: 150% to 110% on entry into force, then to 75% by 2035, above a minimum import price | 27 |
| Beer: 110% to 70% by 2035 | 1 |
| Split: the line's sub-items have different outcomes (43 are vehicle lines with a quota) | 73 |
| Excluded from any commitment | 1,265 |
| **Total** | **12,090** |

## What the UK committed to

| Category | Outcome for originating Indian goods | Entries |
|---|---|---|
| A | Duty free on entry into force | 196 |
| TRQ | Electric, hybrid and hydrogen cars: quota from year six | 6 |
| U | Excluded (mainly pork, chicken, eggs, milled rice and sugar) | 44 |

UK entries cover different amounts of trade: one can be a whole chapter and another a single 8-digit code. Do not read the counts as shares.

## Files

| File | What it holds |
|---|---|
| `data/india-schedule.csv` | India's commitments, one row per tariff line or sub-item |
| `data/uk-schedule.csv` | The UK's commitments, one row per entry |
| `data-dictionary.md` | Every column, its meaning and allowed values |
| `sources.csv` | The three official PDFs, their URLs, licence and checksums |
| `scripts/download.sh` | Fetches the PDFs from GOV.UK and checks their checksums |
| `scripts/build.py` | Rebuilds the CSVs: `uv run --with-requirements requirements.txt scripts/build.py` |
| `scripts/validate.py` | Fails on any row that breaks the contract |
| `scripts/crosscheck.py` | Compares every column with a second reading of the PDFs (needs `pdftotext`) |
| `scripts/prove_checks.py` | Breaks the data on purpose and requires the validator to fail |
| `MUTATION-LOG.txt` | The output of that proof |

## How it is checked

- **Two independent readings.** The build reads the ruled table cells. `crosscheck.py` takes each word and its position from a different tool and rebuilds every printed column. All 13 printed columns match in full and in order, ignoring case and spacing.
- **A validator** checks line counts, code format and order, units, that duty components add up to the base rate, that each category carries the outcome and date Annex 2A gives it, and that the quota and minimum price codes are exactly those Annex 2A lists.
- **The validator is proven** by 28 deliberate faults, each of which it must catch (`MUTATION-LOG.txt`).
- **What the sum check cannot cover:** compound duties such as "20.0% or Rs. 31 per sq.mtr., whichever is higher" are kept as printed, so no sum is possible on those rows. The second reading does cover them.

## Limits

- This is the agreement's schedule, not India's or the UK's current applied tariff. Check the applied rate before a shipment.
- Goods must meet the agreement's rules of origin to get these rates.
- Quota volumes, in-quota rates and the yearly rates for vehicles and alcohol are in Annex 2A, Sections C and D. They are not tabulated here.
- Under Section C, paragraph 3, India excludes zero emission two-wheelers, buses and trucks whatever a line says.
- Year one ran from 15 July to 31 December 2026, so year five starts on 1 January 2030 and year ten on 1 January 2035.
- Text is as printed, including the source's spelling and its stray `<Br>` marks. Units and staging categories are normalised for case and spacing only.
- Line 10604 (HS 85049090) prints its surcharge as "1%" and "1.5%" and leaves it out of the base rate. It is kept as printed.

## How to cite

Yadav, Anil and RAOSCAFF (2026). *India and UK CETA: tariff commitments, line by line*, version 1.0. RAOSCAFF. https://doi.org/10.5281/zenodo.25552489

## Licence

The compilation is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reuse it freely with credit to Anil Yadav and RAOSCAFF. A link to https://raoscaff.com/trade/india-uk is appreciated.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

See also: [India and UK Corridor Brief](https://raoscaff.com/trade/india-uk?src=gh-data-india-uk-ceta-tariff) · [India and New Zealand FTA tariff dataset](https://github.com/raoscaff-png/india-nz-fta-tariff) · [New Zealand and UAE CEPA tariff dataset](https://github.com/raoscaff-png/nz-uae-cepa-tariff) · [RAOSCAFF](https://raoscaff.com?src=gh-data-india-uk-ceta-tariff)
