#!/usr/bin/env python3
"""python3 score_sample.py matches.csv sample_key.csv

Scores a matches file on the sample rows. NOTE: the shipped model was trained
on this sample, so this number is optimistic. For the honest, out-of-fold
estimate run train/train.py.
"""
import csv
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)

key = list(csv.reader(open(sys.argv[2], encoding="utf-8")))[1:]
rows = {a for a, _ in key}
truth = {(a, b) for a, b in key if b}
found = {(r[0], r[1]) for r in csv.reader(open(sys.argv[1], encoding="utf-8")) if r}
mine = {q for q in found if q[0] in rows}
tp = len(mine & truth)
p, r = tp / max(len(mine), 1), tp / max(len(truth), 1)
print("sample (in-sample!) P %.4f R %.4f F1 %.4f" % (p, r, 2 * p * r / max(p + r, 1e-9)))
print("pairs per A row: sample truth %.4f, sample predicted %.4f, all predicted %.4f"
      % (len(truth) / len(rows), len(mine) / len(rows), len(found) / 50000))
