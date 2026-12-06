# The Reconciler

    ./run.sh register_a.csv register_b.csv matches.csv

About 23 s on one core of a 2015 laptop CPU (i5-6300U, Windows, Python 3.12).

## How it works

1. **Normalise** (`reconciler/normalize.py`): legal forms matched on the
   space-free name (so "C oLtd" and "A.G." work), common abbreviations expanded,
   every reading of an ambiguous date kept, shortened cities expanded from the
   full names present in the same files, swapped city/address columns fixed.
2. **Block** (`blocking.py`): only rows sharing a key are compared (name, first
   word, address, date, one-letter-deleted first word, ...).
3. **Filter** (`features.py`): pairs that disagree on year, legal form, city or
   country are dropped. Only 9 of 4,087 known true pairs did so in an earlier
   candidate set (`train/conflicts.py`).
4. **Score**: two small boosted-tree models. The second sees how each pair
   compares with rival candidates for the same rows. Trained offline with
   scikit-learn, exported to plain Python (`model.py`).
5. **registry_ref** (`pipeline.py`): see below.

## registry_ref: a regularity in the data

`A67780472` and `B67780472` share their digits. In the sample every equal-digit
pair is a true match (142 of 142). The program uses this (equal = match, two
different refs = non-match), but first checks that equal-digit pairs agree on
country and legal form; otherwise it ignores the column. The problem statement
does not promise this property. It adds little: F1 0.972 with, 0.969 without.

## Measured (out-of-fold on sample_key.csv)

| | precision | recall | F1 |
|---|---|---|---|
| with registry_ref | 0.989 | 0.955 | 0.972 |
| model only | 0.988 | 0.952 | 0.969 |

`score_sample.py` gives higher numbers because the shipped model was trained on
the sample; do not quote them. Full log: `train/train_log.txt`.

## What it misses

Many of the remaining misses seen during development were companies with a
completely different name in file B and little or nothing else in common
(sometimes only city and legal form). Many false positives were near-identical
names with no date or address to separate them.

## What changed along the way

* First full version: 80 s, too close to the limit.
* Caching and a faster edit distance: about 71 s.
* Rejecting contradictory pairs before comparing them: about 25 s, at roughly
  0.002 F1; larger blocks and a smaller model recovered it.
* Tried and dropped: cutting off tree evaluation earlier (lost recall).

## Retraining

    python train/train.py      # needs numpy, scikit-learn; data/ holds the CSVs
