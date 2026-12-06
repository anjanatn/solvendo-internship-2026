#!/usr/bin/env python3
"""python3 reconcile.py register_a.csv register_b.csv matches.csv"""
import csv
import gc
import math
import sys
import time

from reconciler import model
from reconciler.features import context
from reconciler.pipeline import build, decide

# After the first block of trees, a pair scoring this low cannot recover.
GIVE_UP = -6.5


def score(rows, base, head, tail):
    out = []
    exp = math.exp
    for f in rows:
        s = base
        for tree in head:
            s += tree(f)
        if s > GIVE_UP:
            for tree in tail:
                s += tree(f)
        out.append(1.0 / (1.0 + exp(-s)))
    return out


def main(path_a, path_b, path_out):
    start = time.time()
    # Millions of small objects and no reference cycles: the cycle collector
    # only costs time here.
    gc.disable()

    def log(msg):
        print("[%5.1fs] %s" % (time.time() - start, msg), file=sys.stderr, flush=True)

    a, b, pairs, rows = build(path_a, path_b)
    log("%d x %d rows, %d candidate pairs" % (len(a), len(b), len(pairs)))
    p1 = score(rows, model.A_BASE, model.A_HEAD, model.A_TAIL)
    log("first pass scored")
    rows2 = [c + f for c, f in zip(context(pairs, p1), rows)]
    p2 = score(rows2, model.B_BASE, model.B_HEAD, model.B_TAIL)
    log("second pass scored")
    found, trusted, n_ref = decide(a, b, pairs, p2, model.THRESHOLD)
    log("registry_ref %s (%d equal-digit pairs)"
        % ("trusted" if trusted else "ignored", n_ref))
    with open(path_out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        for i, j in sorted(found):
            w.writerow((a[i].rid, b[j].rid))
    log("wrote %d pairs to %s" % (len(found), path_out))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
