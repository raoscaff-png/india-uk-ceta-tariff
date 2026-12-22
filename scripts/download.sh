#!/bin/sh
# Fetch the official schedules from GOV.UK into source/ and check them.
set -eu
cd "$(dirname "$0")/.."
mkdir -p source
B=https://assets.publishing.service.gov.uk/media
get() { curl -sfL -o "source/$2" "$B/$1/$2"; }
get 687f692d92957f2ec567c6ad uk_india_ceta_annex2a_schedules_tariff_commitments_for_goods.pdf
get 687f696b8adf4250705c9773 uk_india_ceta_annex2a_a_schedules_tariff_commitments_of_india.pdf
get 687f69a177a3acd9f4d0e1cc uk_india_ceta_annex2a_b_schedules_tariff_commitments_of_united_kingdom.pdf
shasum -a 256 -c data/source-files.sha256
