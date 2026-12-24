#!/bin/sh
# Downloads the training data for learned.py into data/ (about 20 MB). Check each source's licence first.
set -e
mkdir -p data/phish data/tranco data/tos
curl -fL https://phish.co.za/latest/phishing-domains-ACTIVE.txt -o data/phish/active.txt
curl -fL https://tranco-list.eu/top-1m.csv.zip -o data/tranco/top.zip
for s in train validation test; do
  curl -fL "https://huggingface.co/datasets/coastalcph/lex_glue/resolve/main/unfair_tos/$s-00000-of-00001.parquet" -o "data/tos/$s.parquet"
done
