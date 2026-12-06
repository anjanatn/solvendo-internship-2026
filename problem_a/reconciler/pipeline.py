"""Load -> block -> score -> decide. Shared by the matcher and the trainer."""
import csv

from .blocking import candidates
from .features import Stats, features, worth_scoring
from .normalize import load_record, resolve_cities


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [load_record(row) for row in csv.DictReader(f)]


def build(path_a, path_b):
    """Return records, candidate (i, j) pairs and their first-stage features."""
    a_recs, b_recs = load(path_a), load(path_b)
    resolve_cities(a_recs + b_recs)
    pairs = []
    for i, js in enumerate(candidates(a_recs, b_recs)):
        a = a_recs[i]
        pairs.extend((i, j) for j in js if worth_scoring(a, b_recs[j]))
    n_a, n_b = {}, {}
    for i, j in pairs:
        n_a[i] = n_a.get(i, 0) + 1
        n_b[j] = n_b.get(j, 0) + 1
    st = Stats(a_recs, b_recs)
    rows = [features(a_recs[i], b_recs[j], st, n_a[i], n_b[j]) for i, j in pairs]
    return a_recs, b_recs, pairs, rows


def ref_pairs(a_recs, b_recs):
    """Pairs whose registry_ref digits are identical (A12345678 / B12345678).

    This regularity was found in the data, not promised by the problem, so it
    is re-checked on every run: unless the equal-digit pairs also agree on
    country and legal form far more often than chance would allow, it is
    ignored and only the name/address/date model is used.
    """
    index = {}
    for j, r in enumerate(b_recs):
        if r.ref:
            index.setdefault(r.ref, []).append(j)
    found = [(i, j) for i, r in enumerate(a_recs) if r.ref
             for j in index.get(r.ref, ())]
    if len(found) < 20:
        return [], False
    ok = total = 0
    for i, j in found:
        a, b = a_recs[i], b_recs[j]
        for x, y in ((a.jur, b.jur), (a.legal, b.legal)):
            if x and y:
                total += 1
                ok += x == y
    trusted = total > 0 and ok / total >= 0.9
    return (found, True) if trusted else ([], False)


def decide(a_recs, b_recs, pairs, probs, threshold, use_ref=True):
    """Final set of (i, j). With a trusted reference: equal digits is a match,
    two different references is a non-match, otherwise the model decides."""
    found, trusted = ref_pairs(a_recs, b_recs) if use_ref else ([], False)
    out = set(found)
    for (i, j), p in zip(pairs, probs):
        if p < threshold:
            continue
        if trusted and a_recs[i].ref and b_recs[j].ref and a_recs[i].ref != b_recs[j].ref:
            continue
        out.add((i, j))
    return out, trusted, len(found)
