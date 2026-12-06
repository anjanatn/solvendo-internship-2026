"""Writes answers.json and claims_check.json from the table below."""
import json

T = "https://treaties.un.org/Pages/ViewDetails.aspx?src=TREATY&clang=_en&mtdsg_no="
BBNJ = T + "XXI-10&chapter=21"
ROME = T + "XVIII-10&chapter=18"
ATT = T + "XXVI-8&chapter=26"
TPNW = T + "XXVI-9&chapter=26"
PARIS = T + "XXVII-7-d&chapter=27"
NATO = "https://www.nato.int/en/about-us/organization/nato-member-countries"
NATOT = "https://www.nato.int/en/about-us/organization/founding-treaty"
WTO = "https://www.wto.org/english/thewto_e/"
RSTAT = "https://www.icc-cpi.int/sites/default/files/2024-05/Rome-Statute-eng.pdf"
BTEXT = "https://treaties.un.org/doc/Treaties/2023/06/20230620%2004-28%20PM/Ch_XXI_10.pdf"
S, C, U = "supported", "contradicted", "unverifiable"

A = [
 (1, S, .99, BBNJ, "UNTC header: entry into force 17 January 2026, under article 68(1)."),
 (2, C, .98, WTO + "whatis_e/tif_e/org6_e.htm (member count from https://www.wto.org/library/countrylib.js)", "WTO's own member counter is 166, last member joined 30/08/2024; 164 is out of date."),
 (3, S, .98, NATO, "NATO page: Sweden deposited its instrument of accession on 7 March 2024, becoming the 32nd member country."),
 (4, U, .93, "None found. UNTC Rome Statute status (" + ROME + ") records only the withdrawal notification and its 29 May 2026 revocation.", "No official publication of any internal legal assessment found; the only stated source is press coverage."),
 (5, C, .98, ROME, "UNTC header: Signatories 137, Parties 125; the claim gives the signatory figure as states parties."),
 (6, S, .99, NATOT, "NATO page: the Treaty was signed in Washington on 4 April 1949 by 12 founding members."),
 (7, C, .97, TPNW + " ; https://treaties.un.org/doc/Publication/CN/2026/CN.269.2026-Eng.pdf", "Tonga acceded 7 July 2026, but UNTC shows only 75 parties on 5 December, so it cannot be the 100th state party (100 fits signatories and parties combined)."),
 (8, S, .99, ATT, "UNTC header: entry into force 24 December 2014, in accordance with article 22."),
 (9, C, .80, RSTAT + " (Article 126)", "Article 126 states no date; it gives a formula (first day of the month after the 60th day following the 60th deposit). 1 July 2002 is recorded by the depositary, not specified by the article."),
 (10, C, .99, PARIS + " (US footnote)", "Two withdrawals: effective 4 November 2020 and, after rejoining, effective 27 January 2026."),
 (11, S, .99, WTO + "countries_e/timor_leste_e.htm", "WTO page: Timor-Leste has been a member since 30 August 2024."),
 (12, U, .97, "None. The claim concerns private indications in a closed session; no public document can record them.", "Rests on anonymous diplomats."),
 (13, S, .97, ROME, "UNTC: United States signed 31 December 2000; no ratification entry (a footnote records its later notice of no intention to ratify)."),
 (14, C, .99, NATO, "NATO page: Finland joined 4 April 2023 but Sweden joined 7 March 2024."),
 (15, S, .99, TPNW, "UNTC header: entry into force 22 January 2021, in accordance with article 15."),
 (16, C, .98, TPNW + " ; https://treaties.un.org/doc/Publication/CN/2026/CN.269.2026-Eng.pdf", "Tonga's entry is '7 Jul 2026 a' (accession) with no signature; it neither signed nor ratified."),
 (17, C, .97, ATT, "UNTC header: Signatories 130, Parties 118; 130 is not the number of states parties."),
 (18, U, .45, "https://documents.un.org/api/symbol/access?s=A/81/6%20(Sect.%208)&l=en&t=pdf (para 8.I.108(e), table 8.I.43) ; A/80/6 (Sect. 8) table 8.I.43", "Budget books show Treaty Section posts 25 (2025) to 22 (2026), two abolished 1 June 2026 under res. 80/242, but they count posts, not staff assigned, and do not call this a liquidity measure."),
 (19, C, .99, BTEXT + " (Article 68(1))", "Article 68(1) says 120 days after the sixtieth instrument, not 60."),
 (20, S, .99, ATT + " (US footnote)", "UNTC reproduces the 18 July 2019 communication: no intention to become a party, no legal obligations from the 2013 signature."),
 (21, C, .98, WTO + "acc_e/a1_comoros_e.htm", "WTO: Comoros became the 165th member on 21 August 2024; Timor-Leste was 166th."),
 (22, S, .99, PARIS, "UNTC header: entry into force 4 November 2016, under article 21(1)."),
 (23, U, .96, "None. A confidential annex is not public by definition.", "Rests on unnamed diplomatic sources."),
 (24, S, .97, ROME, "UNTC: Russia signed 13 September 2000, no ratification; on 30 November 2016 it notified it would not become a party."),
 (25, S, .99, NATO, "NATO page: on 27 March 2020 North Macedonia became the 30th member."),
 (26, C, .98, TPNW, "UNTC header: Signatories 96, Parties 75; 96 is the signatory figure."),
 (27, U, .96, "None. The claim concerns a privately circulated, never tabled draft.", "Rests on unnamed conference participants."),
 (28, C, .98, BBNJ, "UNTC header and table: 145 signatories, not 117; signature closed 20 September 2025."),
 (29, U, .93, "None found. Checked the Conference's final report A/CONF.232/2023/5, which does not settle it.", "No official count of open versus closed drafting committee sessions found."),
 (30, S, .99, NATO, "NATO page: Montenegro became a member on 5 June 2017."),
]

answers = [dict(claim_id="c-%02d" % n, verdict=v, confidence=c, primary_source=s, reasoning=r)
           for n, v, c, s, r in A]
json.dump(answers, open("answers.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

n = len(A)
right = sum(c for _, _, c, _, _ in A)
# Expected Brier if each confidence is the true chance of being right.
brier = sum(c * 1.5 * (1 - c) ** 2 +
            (1 - c) * (c ** 2 + (1 - (1 - c) / 2) ** 2 + ((1 - c) / 2) ** 2)
            for _, _, c, _, _ in A) / n
print("expected correct %.2f  expected brier %.4f" % (right, brier))
json.dump({
 "expected_correct": 28, "expected_brier": 0.09,
 "how_you_measured": "No answer key exists, so this is a self-estimate. Treating each stated confidence as the true probability of being right gives about %.1f correct and a Brier score of about %.3f; I claim slightly worse on both because my errors may be correlated (for example if the marker reads attribution claims such as c-09, or the budget-post evidence on c-18, differently from me). Supported and contradicted verdicts rest on official pages and documents downloaded on 5 December 2026 (UN Treaty Collection status shown as at 5 December 2026, treaty texts, NATO, WTO, UN budget documents). Unverifiable verdicts mean I found no public document that settles the claim; for claims about private or closed matters that follows from what is claimed rather than from an exhaustive search." % (right, brier),
}, open("claims_check.json", "w", encoding="utf-8"), indent=1)
