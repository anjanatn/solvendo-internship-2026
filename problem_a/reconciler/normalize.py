"""Turn one raw CSV row into a comparable record. Standard library only."""
import re

# Legal forms, matched against the end of the name with all spaces removed, so
# that "C oLtd", "HoldingsL tda." and "A.G." are all handled. Longest first.
_SUFFIXES = sorted({
    "kabushikikaisha": "kk", "kk": "kk",
    "aktiengesellschaft": "ag", "ag": "ag",
    "privatelimited": "pvt", "pvtlimited": "pvt", "privateltd": "pvt",
    "pvtltd": "pvt", "pltd": "pvt",
    "ptelimited": "pte", "pteltd": "pte",
    "colimited": "coltd", "coltd": "coltd",
    "limited": "ltd", "ltd": "ltd", "ltda": "ltda",
    "incorporated": "inc", "inc": "inc",
    "corporation": "corp", "corp": "corp",
    "gmbh": "gmbh", "sarl": "sarl", "llc": "llc", "plc": "plc",
    "fze": "fze", "sa": "sa", "bv": "bv", "nv": "nv",
}.items(), key=lambda kv: -len(kv[0]))

_ABBREV = {
    "intl": "international", "os": "overseas", "bros": "brothers",
    "inds": "industries", "ind": "industries", "tech": "technologies",
    "pharma": "pharmaceuticals", "ent": "enterprises", "engg": "engineering",
    "elec": "electronics", "infra": "infrastructure", "chem": "chemicals",
    "mfg": "manufacturing", "svcs": "services", "hldgs": "holdings",
}
# Words that carry almost no identity.
_STOP = {"and", "co"}

_MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def split_name(raw):
    """Return (tokens without legal form, legal form class or '')."""
    s = raw.lower().replace("o/s", "overseas").replace("&", " and ")
    s = s.replace(".", "")
    words = _NON_ALNUM.sub(" ", s).split()
    joined = "".join(words)
    legal, cut = "", 0
    for suffix, cls in _SUFFIXES:
        if joined.endswith(suffix) and len(joined) > len(suffix):
            legal, cut = cls, len(suffix)
            break
    while cut > 0 and words:
        w = words[-1]
        if len(w) <= cut:
            cut -= len(w)
            words.pop()
        else:
            words[-1] = w[:-cut]
            cut = 0
    # "Co" belonging to "Co Ltd" is already gone; drop connectors.
    tokens = [_ABBREV.get(w, w) for w in words if w not in _STOP]
    return tokens, legal


_DATES = {}


def parse_date(raw):
    """Cached _parse_date: the same date strings recur."""
    hit = _DATES.get(raw)
    if hit is None:
        hit = _DATES[raw] = _parse_date(raw)
    return hit


def _parse_date(raw):
    """Return (year, frozenset of possible (month, day)). year 0 = unknown.

    An all-numeric date such as 02/03/1955 keeps both readings.
    """
    s = raw.strip().lower()
    none = frozenset()
    if not s:
        return 0, none
    if len(s) == 4 and s.isdigit():
        return int(s), none
    p = re.split(r"[-/ .]+", s)
    if len(p) != 3:
        return 0, none
    try:
        if len(p[0]) == 4:
            return int(p[0]), frozenset([(int(p[1]), int(p[2]))])
        year = int(p[2])
        if p[1][:3] in _MONTHS:
            return year, frozenset([(_MONTHS[p[1][:3]], int(p[0]))])
        x, y = int(p[0]), int(p[1])
    except ValueError:
        return 0, none
    out = set()
    if y <= 12:
        out.add((y, x))
    if x <= 12:
        out.add((x, y))
    return year, frozenset(out)


class Record:
    __slots__ = ("rid", "jur", "city", "addr", "addrnum", "year", "md",
                 "ref", "tokens", "legal", "body", "core", "rest", "bigrams",
                 "sortrest", "letters")


def _looks_like_address(s):
    return any(c.isdigit() for c in s)


def load_record(row):
    r = Record()
    r.rid = row["record_id"].strip()
    r.jur = row.get("jurisdiction", "").strip().upper()
    city = row.get("city", "").strip()
    addr = row.get("address_line", "").strip()
    # Some rows have the two columns swapped.
    if _looks_like_address(city):
        city, addr = addr, city
    if not city and "," in addr:
        city = addr.rsplit(",", 1)[1].strip()
    r.city = city
    head = addr.rsplit(",", 1)[0] if "," in addr else addr
    r.addr = _NON_ALNUM.sub(" ", head.lower()).strip()
    m = re.search(r"\d+", r.addr)
    r.addrnum = m.group() if m else ""
    r.year, r.md = parse_date(row.get("incorporated", ""))
    r.ref = re.sub(r"\D", "", row.get("registry_ref", ""))
    r.tokens, r.legal = split_name(row.get("name", ""))
    r.body = "".join(r.tokens)
    r.core = r.tokens[0] if r.tokens else ""
    r.rest = frozenset(r.tokens[1:])
    r.sortrest = " ".join(sorted(r.rest))
    b = r.body
    # (letter, k) for the k-th copy of each letter: a multiset as a set, so
    # that swapped letters and moved spaces cost nothing.
    seen = {}
    letters = []
    for c in b:
        seen[c] = k = seen.get(c, 0) + 1
        letters.append((c, k))
    r.letters = frozenset(letters)
    r.bigrams = frozenset(b[i:i + 2] for i in range(len(b) - 1))
    return r


def resolve_cities(records):
    """Expand shortened cities ("SIN", "MUN") using the full names seen in the
    same data, so no city list is hard-coded."""
    counts = {}
    for r in records:
        c = r.city.lower()
        if len(c) > 3:
            counts[c] = counts.get(c, 0) + 1
    by_prefix = {}
    for c, n in counts.items():
        p = c[:3]
        if n > by_prefix.get(p, ("", 0))[1]:
            by_prefix[p] = (c, n)
    jur = {}
    for r in records:
        c = r.city.lower()
        if len(c) == 3 and c in by_prefix:
            c = by_prefix[c][0]
        r.city = c
        if c and r.jur:
            d = jur.setdefault(c, {})
            d[r.jur] = d.get(r.jur, 0) + 1
    # A missing country can be read off the city.
    best = {c: max(d, key=d.get) for c, d in jur.items()}
    for r in records:
        if not r.jur:
            r.jur = best.get(r.city, "")
