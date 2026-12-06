"""Pair features. registry_ref is deliberately NOT a feature (see pipeline.py)."""
from math import log

NAMES = [
    "body_eq", "dice", "edit", "edit_n", "core_eq", "core_edit", "core_rare",
    "rest_jac", "rest_eq", "rest_soft", "prefix", "legal", "date", "year_gap",
    "city", "addr", "jur", "len_min", "name_empty", "a_name_n", "b_name_n",
    "a_addr_n", "a_date_n", "n_cand_a", "n_cand_b", "bag", "unmatched",
    "legal_raw_conflict",
]


_PEQ = {}
_DIST = {}


def levenshtein(a, b):
    """Myers bit-parallel edit distance, with the per-word bit table and the
    result cached (names repeat a lot across and within the two files)."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    key = (a, b)
    score = _DIST.get(key)
    if score is not None:
        return score
    m = len(b)
    if not m:
        return len(a)
    peq = _PEQ.get(b)
    if peq is None:
        peq = _PEQ[b] = {}
        bit = 1
        for c in b:
            peq[c] = peq.get(c, 0) | bit
            bit <<= 1
    mask = (1 << m) - 1
    last = 1 << (m - 1)
    pv, mv, score = mask, 0, m
    get = peq.get
    for c in a:
        eq = get(c, 0)
        xh = (((eq & pv) + pv) ^ pv) | eq | mv
        ph = mv | (mask ^ ((xh | pv) & mask))
        mh = pv & xh
        if ph & last:
            score += 1
        elif mh & last:
            score -= 1
        ph = (ph << 1) | 1
        xv = eq | mv
        pv = ((mh << 1) | ~(xv | ph)) & mask
        mv = ph & xv
    _DIST[key] = score
    return score


_NEAR = {}


def near(w, v):
    """Are two words the same word, truncated or mistyped? Cached: the same
    word pairs recur many thousands of times."""
    k = (w, v)
    hit = _NEAR.get(k)
    if hit is None:
        hit = _NEAR[k] = (v.startswith(w) or w.startswith(v) or
                          levenshtein(w, v) <= (2 if len(w) > 4 else 1))
    return hit


class Stats:
    """How common names, addresses and dates are: a shared rare value is strong
    evidence, a shared common one is weak."""

    def __init__(self, a_recs, b_recs):
        self.core, self.a_name, self.b_name = {}, {}, {}
        self.addr, self.date = {}, {}
        for recs, names in ((a_recs, self.a_name), (b_recs, self.b_name)):
            for r in recs:
                _inc(self.core, r.core)
                _inc(names, r.body)
                if r.addr:
                    _inc(self.addr, (r.addr, r.city))
                if r.md:
                    _inc(self.date, (r.year, min(r.md)))


def _inc(d, k):
    d[k] = d.get(k, 0) + 1


def date_level(a, b):
    """0 missing, 1 conflict, 2 same year but different day, 3 year agrees and
    one side has only a year, 4 same day through day/month swap, 5 same day."""
    if not a.year or not b.year:
        return 0
    if a.year != b.year:
        return 1
    if not a.md or not b.md:
        return 3
    common = a.md & b.md
    if common:
        return 5
    if any((d, m) in b.md for m, d in a.md):
        return 4
    return 2


def agreement(x, y):
    """0 missing, 1 different, 2 same."""
    if not x or not y:
        return 0
    return 2 if x == y else 1


def addr_level(a, b):
    if not a.addr or not b.addr:
        return 0
    if a.addr == b.addr:
        return 3
    return 2 if a.addrnum and a.addrnum == b.addrnum else 1


def legal_level(a, b):
    if not a.legal or not b.legal:
        return 0
    if a.legal == b.legal:
        return 3
    family = ("ltd", "pvt", "pte", "coltd", "ltda")
    return 2 if a.legal in family and b.legal in family else 1


def contradicts(a, b):
    """Both sides state a year, legal form, city or country and they differ.
    Removes most candidates; about 0.2% of known true pairs look like this."""
    if a.year and b.year and a.year != b.year:
        return True
    if a.city and b.city and a.city != b.city:
        return True
    if a.jur and b.jur and a.jur != b.jur:
        return True
    return legal_level(a, b) == 1


def worth_scoring(a, b):
    """Cheap filter that removes pairs with no real evidence."""
    if contradicts(a, b) and not (a.body == b.body and a.addr == b.addr
                                  and a.body and a.addr):
        return False
    if not a.body or not b.body:
        return addr_level(a, b) == 3 or date_level(a, b) >= 4
    if addr_level(a, b) == 3 and a.city == b.city:
        return True
    same_day = date_level(a, b) >= 4
    if same_day and agreement(a.city, b.city) != 1 and legal_level(a, b) != 1:
        return True
    n = min(len(a.body), len(b.body))
    if n >= 5 and a.body[:n] == b.body[:n]:
        return True
    x, y = a.bigrams, b.bigrams
    total = len(x) + len(y)
    dice = 2.0 * len(x & y) / total if total else 0.0
    if dice < 0.275:
        return False
    if same_day or addr_level(a, b) == 3 or dice >= 0.78:
        return True
    if a.core == b.core:
        return not a.rest or not b.rest or (dice >= 0.6 and bool(a.rest & b.rest))
    return dice >= 0.65 and (a.core[:2] == b.core[:2] or
                             (a.rest == b.rest and a.core[-2:] == b.core[-2:]))


def features(a, b, st, n_cand_a, n_cand_b):
    x, y = a.bigrams, b.bigrams
    total = len(x) + len(y)
    dice = 2.0 * len(x & y) / total if total else 0.0
    lo, hi = sorted((len(a.body), len(b.body)))
    if lo:
        edit = levenshtein(a.body, b.body)
        edit_n = edit / hi
        core_edit = levenshtein(a.core, b.core) / max(len(a.core), len(b.core))
        prefix = 1 if a.body.startswith(b.body) or b.body.startswith(a.body) else 0
    else:
        edit, edit_n, core_edit, prefix = 99, 1.0, 1.0, 0
    core_eq = 1 if a.core and a.core == b.core else 0
    union = len(a.rest | b.rest)
    jac = len(a.rest & b.rest) / union if union else 1.0
    # Share of the shorter side's other words that have a near-twin.
    short, long_ = (a.rest, b.rest) if len(a.rest) <= len(b.rest) else (b.rest, a.rest)
    soft = 0.0
    unmatched = len(long_) - len(short)
    if short:
        for w in short:
            if w in long_:
                soft += 1
                continue
            for v in long_:
                if near(w, v):
                    soft += 1
                    break
        unmatched += len(short) - int(soft)
        soft /= len(short)
    return [
        1 if lo and a.body == b.body else 0,
        dice, edit if edit < 40 else 40, edit_n, core_eq, core_edit,
        log(st.core.get(a.core, 1)) if core_eq else -1.0,
        jac, 1 if a.rest == b.rest else 0, soft, prefix,
        legal_level(a, b), date_level(a, b),
        min(abs(a.year - b.year), 50) if a.year and b.year else -1,
        agreement(a.city, b.city), addr_level(a, b), agreement(a.jur, b.jur),
        lo, 0 if lo else 1,
        st.a_name.get(a.body, 0), st.b_name.get(b.body, 0),
        st.addr.get((a.addr, a.city), 0) if a.addr else 0,
        st.date.get((a.year, min(a.md)), 0) if a.md else 0,
        n_cand_a, n_cand_b,
        len(a.letters ^ b.letters) if lo else 40,
        unmatched,
        1 if a.jur and b.jur and a.jur != b.jur and a.city != b.city else 0,
    ]


def context(pairs, probs):
    """Second-stage features: how does this pair compare with the other
    candidates of the same A row and of the same B row?"""
    best = [{}, {}]
    mass = [{}, {}]
    for pair, p in zip(pairs, probs):
        for side in (0, 1):
            k = pair[side]
            top = best[side].get(k, (0.0, 0.0))
            if p > top[0]:
                best[side][k] = (p, top[0])
            elif p > top[1]:
                best[side][k] = (top[0], p)
            mass[side][k] = mass[side].get(k, 0.0) + p
    out = []
    for pair, p in zip(pairs, probs):
        row = [p]
        for side in (0, 1):
            first, second = best[side][pair[side]]
            rival = second if p >= first else first
            row += [rival, p - rival, mass[side][pair[side]] - p]
        out.append(row)
    return out
