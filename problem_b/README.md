# The Verifier

Files: `answers.json` (30 verdicts), `claims_check.json` (expected score),
`build_answers.py` (regenerates both).

    python3 check_format.py answers.json claims.json

## Method

1. Fetched the documents that establish each fact: UN Treaty Collection status
   pages (shown as at 5 December 2026; claims are dated 4 December), the Rome
   Statute and BBNJ texts, NATO and WTO pages, UN budget documents.
2. Used web search to locate documents and background, not as evidence for a
   supported or contradicted verdict.
3. Counted treaty participation from the status tables as well as the headers.

## Traps found

| Claim | Trap |
|---|---|
| c-05, c-17, c-26 | signatory or other figures offered as "states parties" |
| c-07 | 100 is parties plus signatories; parties were 75 |
| c-09 | the date is real, but Article 126 does not state it |
| c-16 | accession described as signature then ratification |
| c-19 | 60 days instead of 120 |
| c-02, c-21 | stale member count; 165th member called 166th |

## Least certain

**c-18** (confidence 0.45). A/81/6 (Sect. 8) shows the Treaty Section
(subprogramme 6) with 22 posts approved for 2026, against 25 for 2025 in
A/80/6 (Sect. 8), and says two posts were abolished effective 1 June 2026 under
General Assembly resolution 80/242. That is close to "supported". I chose
"unverifiable" because the documents count posts, not staff assigned, and do not
attribute the cut to "liquidity measures". Reasonable readers could differ.

**c-09** (0.80). Marked contradicted because the claim is about what Article 126
specifies.

## Limits

* For c-12, c-23 and c-27 the verdict follows from the private nature of what is
  claimed; I did not search exhaustively. For c-04 and c-29 one search and a
  check of the obvious official record found nothing that settles them.
* No answer key exists; the expected score is a self-estimate.
