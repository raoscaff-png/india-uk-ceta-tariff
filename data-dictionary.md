# Data dictionary

## data/india-schedule.csv

| Column | Meaning |
|---|---|
| `s_no` | Line number printed in the schedule, 1 to 12090 |
| `sub_item` | 1 for the numbered line, 2 and up for unnumbered rows printed under the same code |
| `hs8` | HS code at 8 digits (HS 2022). Keep it as text: codes can start with 0 |
| `description` | Description as printed. Read "Other" with its HS code: parent headings are not printed as rows |
| `unit` | Unit as printed, normalised for case and spacing. Empty on some vehicle sub-items |
| `bcd` | Basic Customs Duty: a percentage, or a compound duty in words |
| `aidc` | Agriculture, Infrastructure and Development Cess, % |
| `health_cess` | Health Cess, % |
| `sws` | Social Welfare Surcharge, as printed |
| `base_rate` | Base rate: the sum of the four columns above, or a compound duty in words |
| `staging_category` | Category defined in Annex 2A, Section C, paragraph 2 |
| `end_treatment` | What that category ends at |
| `end_date` | When it reaches that, ISO date. Empty for quotas and exclusions |
| `annex_2a_para` | Section and paragraph that set the rule |
| `source_doc` | Source PDF file name |
| `page` | Page of the PDF, counted from its first page |

## data/uk-schedule.csv

| Column | Meaning |
|---|---|
| `commodity_code` | Chapter, heading or commodity code as printed, 2 to 8 digits with dots. Keep it as text |
| `description` | Indicative description as printed |
| `staging_category` | `A`, `TRQ` or `U`, defined in Annex 2A, Section D, paragraph 1 |
| `end_treatment`, `end_date`, `annex_2a_para`, `source_doc`, `page` | As above |
