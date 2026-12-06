"""Offline training. Needs numpy + scikit-learn; the matcher itself does not.

    python train/train.py        (run from the problem_a folder)

Labels: (1) every candidate of the 2,500 sample_key rows; (2) outside those,
candidates where both rows carry a registry_ref, labelled by digit equality.
registry_ref is never a model feature. All reported scores are out-of-fold.
Writes reconciler/model.py.
"""
import csv
import gc
import sys

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, ".")
from reconciler.features import NAMES, context  # noqa: E402
from reconciler.pipeline import build, decide, ref_pairs  # noqa: E402

gc.disable()
FOLDS = 5


def make(trees, leaves):
    return HistGradientBoostingClassifier(
        max_iter=trees, max_leaf_nodes=leaves, learning_rate=0.12,
        min_samples_leaf=30, l2_regularization=1.0, early_stopping=False,
        random_state=0)


def export(name, model, n_first):
    """Write one boosted model as plain Python functions."""
    out = []
    for t, (pred,) in enumerate(model._predictors):
        nodes = pred.nodes

        def walk(k, depth):
            pad = "    " * depth
            n = nodes[k]
            if n["is_leaf"]:
                out.append("%sreturn %.6g" % (pad, n["value"]))
                return
            out.append("%sif f[%d] <= %.9g:" % (pad, n["feature_idx"], n["num_threshold"]))
            walk(n["left"], depth + 1)
            walk(n["right"], depth)

        out.append("def _%s%d(f):" % (name, t))
        walk(0, 1)
        out.append("")
    n = len(model._predictors)
    fn = lambda lo, hi: ", ".join("_%s%d" % (name, t) for t in range(lo, hi))
    out.append("%s_BASE = %.9g" % (name.upper(), float(model._baseline_prediction.ravel()[0])))
    out.append("%s_HEAD = (%s,)" % (name.upper(), fn(0, n_first)))
    out.append("%s_TAIL = (%s,)" % (name.upper(), fn(n_first, n)))
    out.append("")
    return out


def prf(pred, truth):
    tp = len(pred & truth)
    p = tp / max(len(pred), 1)
    r = tp / max(len(truth), 1)
    return p, r, 2 * p * r / max(p + r, 1e-9)


a, b, pairs, rows = build("data/register_a.csv", "data/register_b.csv")
X = np.array(rows, dtype=np.float64)
ai = {r.rid: i for i, r in enumerate(a)}
bi = {r.rid: j for j, r in enumerate(b)}
key_rows = list(csv.reader(open("data/sample_key.csv")))[1:]
sample = {ai[x] for x, _ in key_rows}
truth = {(ai[x], bi[y]) for x, y in key_rows if y}

y = np.full(len(pairs), -1, dtype=np.int8)
for k, (i, j) in enumerate(pairs):
    if i in sample:
        y[k] = (i, j) in truth
    elif a[i].ref and b[j].ref:
        y[k] = a[i].ref == b[j].ref
lab = y >= 0
fold = np.array([i for i, _ in pairs]) % 997 % FOLDS
print("pairs", len(pairs), "labelled", lab.sum(), "positive", (y == 1).sum())

p1 = np.zeros(len(pairs))
for f in range(FOLDS):
    m = make(60, 15).fit(X[lab & (fold != f)], y[lab & (fold != f)])
    p1[fold == f] = m.predict_proba(X[fold == f])[:, 1]
X2 = np.hstack([np.array(context(pairs, p1.tolist())), X])
p2 = np.zeros(len(pairs))
for f in range(FOLDS):
    m = make(40, 7).fit(X2[lab & (fold != f)], y[lab & (fold != f)])
    p2[fold == f] = m.predict_proba(X2[fold == f])[:, 1]


def evaluate(probs, t, use_ref):
    found, _, _ = decide(a, b, pairs, probs, t, use_ref)
    return prf({q for q in found if q[0] in sample}, truth)


for label, probs in (("stage1", p1.tolist()), ("stage2", p2.tolist())):
    for use_ref in (False, True):
        for t in (0.35, 0.45, 0.55, 0.65):
            print(label, "ref" if use_ref else "noref", t,
                  "P %.4f R %.4f F1 %.4f" % evaluate(probs, t, use_ref), flush=True)

# Uncertainty of the headline number: resample the 2,500 A rows.
found, _, _ = decide(a, b, pairs, p2.tolist(), 0.55, True)
per = {i: [0, 0, 0] for i in sample}
for q in found:
    if q[0] in sample:
        per[q[0]][0] += 1
        per[q[0]][2] += q in truth
for q in truth:
    per[q[0]][1] += 1
v = np.array(list(per.values()))
rng = np.random.default_rng(0)
boot = []
for _ in range(2000):
    s = v[rng.integers(0, len(v), len(v))].sum(0)
    boot.append(2 * s[2] / (s[0] + s[1]))
print("bootstrap 95% F1", np.percentile(boot, [2.5, 97.5]).round(4))

# Independent check on recall: the equal-reference pairs outside the sample,
# scored by the model alone (out-of-fold).
other = {q for q in ref_pairs(a, b)[0] if q[0] not in sample}
model_only, _, _ = decide(a, b, pairs, p2.tolist(), 0.55, False)
print("model-only recall on %d ref pairs outside sample: %.4f"
      % (len(other), len(other & model_only) / len(other)))

wrong = [(p2[k], pairs[k]) for k in range(len(pairs))
         if pairs[k][0] in sample and (p2[k] >= 0.55) != (pairs[k] in truth) and p2[k] > 0.1]
for p, (i, j) in wrong[:12]:
    print("FP" if p >= 0.55 else "FN", round(p, 2))
    for r in (a[i], b[j]):
        print("   ", r.rid, r.tokens, r.legal, r.city, r.addr, r.year, sorted(r.md), r.jur, r.ref)

m1 = make(60, 15).fit(X[lab], y[lab])
m2 = make(40, 7).fit(X2[lab], y[lab])
code = ['"""Generated by train/train.py. Do not edit."""', ""]
code += export("a", m1, 12) + export("b", m2, 10)
code += ["N_FEATURES = %d" % len(NAMES), "THRESHOLD = 0.55", ""]
open("reconciler/model.py", "w").write("\n".join(code))
