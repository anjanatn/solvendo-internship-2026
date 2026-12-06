"""Which disagreements ever occur between rows known to be the same company?"""
import collections, csv, gc, sys
gc.disable()
sys.path.insert(0, ".")
from reconciler.features import agreement, date_level, legal_level
from reconciler.pipeline import build, ref_pairs

a, b, pairs, rows = build("data/register_a.csv", "data/register_b.csv")
ai = {r.rid: i for i, r in enumerate(a)}
bi = {r.rid: j for j, r in enumerate(b)}
key = {(ai[x], bi[y]) for x, y in list(csv.reader(open("data/sample_key.csv")))[1:] if y}
true = key | set(ref_pairs(a, b)[0])
for name, s in (("true", true), ("candidates", set(pairs))):
    c = collections.Counter()
    for i, j in s:
        x, y = a[i], b[j]
        d = date_level(x, y)
        flags = (("year_conflict", d == 1), ("day_conflict", d == 2),
                 ("legal_conflict", legal_level(x, y) == 1),
                 ("city_conflict", agreement(x.city, y.city) == 1),
                 ("jur_conflict", agreement(x.jur, y.jur) == 1))
        for k, v in flags:
            c[k] += v
        c["any_of_year_legal_city_jur"] += any(v for k, v in flags if k != "day_conflict")
    print(name, len(s), dict(c))
