"""Candidate generation: only pairs that share at least one key are compared."""

# A key shared by more than this many (A rows x B rows) says too little.
MAX_BLOCK = 400


def keys(r):
    if r.body:
        yield "n" + r.body
        yield "h" + r.body[:7] + "|" + r.legal + "|" + r.city
        yield "t" + r.body[-9:] + "|" + r.city
    if r.core:
        yield "cl" + r.core + "|" + r.legal + "|" + r.jur
        yield "cc" + r.core + "|" + r.city
        for t in r.rest:
            yield "ct" + r.core + "|" + t
        # One deleted character: survives a typo inside the first word.
        if len(r.core) >= 4:
            tail = "|" + r.sortrest + "|" + r.legal
            yield "d" + r.core + tail
            for i in range(len(r.core)):
                yield "d" + r.core[:i] + r.core[i + 1:] + tail
    if r.sortrest and r.city:
        yield "r" + r.sortrest + "|" + r.city + "|" + r.legal
    if r.addr and r.city:
        yield "a" + r.addr + "|" + r.city
    if r.year:
        for m, d in r.md:
            day = "%d-%d-%d" % (r.year, m, d)
            yield "dc" + day + "|" + r.city
            yield "dl" + day + "|" + r.legal + "|" + r.jur
            if r.core:
                yield "do" + day + "|" + r.core
        if r.core:
            yield "yc" + str(r.year) + "|" + r.core
        if r.sortrest:
            yield "yr%d|%s|%s" % (r.year, r.sortrest, r.legal)


def candidates(a_recs, b_recs):
    """Return, for each A index, the sorted list of candidate B indexes."""
    index = {}
    for j, r in enumerate(b_recs):
        for k in keys(r):
            index.setdefault(k, []).append(j)
    a_keys = []
    a_count = {}
    for r in a_recs:
        ks = [k for k in set(keys(r)) if k in index]
        a_keys.append(ks)
        for k in ks:
            a_count[k] = a_count.get(k, 0) + 1
    out = []
    for ks in a_keys:
        found = set()
        for k in ks:
            js = index[k]
            if len(js) * a_count[k] <= MAX_BLOCK:
                found.update(js)
        out.append(sorted(found))
    return out
