# Data integrity check, 27 November 2026

Everything the site shows is computed from the data files in this repository (`library.js`, `standards.js`). No figure on the site is typed in by hand, with two exceptions that were checked against the documents: the inauguration date of the Commission (2 November 1987, Addis Ababa) and that all African Union member states except Morocco are parties to the African Charter ("54 States Parties" in the Commission's own texts).

The scripts that ran these checks are in `pipeline/`: `integrity.py`, `sessions_check.py`, `doc_year.py` and `layout_audit.py`.

## Recommendations (standard-setting section)

| Check | Result |
|---|---|
| Recommendations shown | 4,394, from 813 documents |
| Each recommendation appears word for word in its source document | 4,394 of 4,394. In 102 of them, from three badly converted PDFs (the Study Group on Freedom of Association and Assembly report, the Luanda Guidelines and the study on conflict situations), broken ligatures were repaired, for example "Na onal" back to "National" |
| The same text shown more than once | 99 duplicates removed: texts that appeared in two documents, for example a resolution and the press release quoting it. The version from the more authoritative document is kept. 3 near-identical pairs remain |
| A text cited before it existed | 5 remain, and all 5 are genuine: a resolution asking for a text to be drafted or adopted before it was (for example the 2015 call to develop the Guidelines on Access to Information and Elections) |
| States named | All 52 states tagged on a recommendation are African Union members, and each is named in the recommendation or is the state the document concerns |
| "Respondent State" used outside decisions on communications | 0 |
| Recommendations with no year | 21, where the source date is clearly wrong and no other evidence gives one |

Filters added after hand-checking samples removed narrative or procedural paragraphs that looked like recommendations: reported speech ("the Minister said"), delegation lists, court rules reprinted in a publication, footnote citations and running headers.

## Dates

The dates on achpr.au.int are sometimes upload dates, and sometimes plainly wrong: a 2018 concluding observation is dated 29 April 1998. A year is now taken, in this order, from:

1. the resolution number (ACHPR/Res.433(LXV)2019 means 2019), checked against the session numeral and the site date;
2. the year in the title, for mission reports;
3. the date on achpr.au.int, unless it is 3 or more years after the linked session (an upload date);
4. never earlier than the reporting period of a state report or the year in a communication number (260/2002). When it would be, the linked session or the session named in the text is used.

On 37 documents the year shown differs from the date on achpr.au.int. The site shows the corrected year with a note, and keeps the site's own date next to it.

Session dates were checked against how the documents cite them. Two were wrong in the source listing and are corrected: the 16th Ordinary Session (1994, listed as 1993) and the 32nd Ordinary Session (17 to 23 October 2002, listed as 2003). One document is dated in the future (the 90th Ordinary Session, February 2027). It is marked "Upcoming" and is left out of "Latest in the record".

## The 33 standards

Each adoption year was looked up in the documents themselves. Changes:

- Principles and Guidelines on Economic, Social and Cultural Rights: **2010**, not 2011 (eleven documents say adopted at the 48th Ordinary Session, 2010).
- Joint General Comment on ending child marriage: **2017**, not 2018 (adopted with the African Children's Committee in 2017; published in 2018).
- Ouagadougou Declaration: 2003, now linked to the Commission's resolution adopting it (ACHPR/Res.64, 2003).

Two keep the year shown on achpr.au.int because no document states when they were adopted. Both are marked with an asterisk on the site:

- Tunis Reporting Guidelines on economic, social and cultural rights (2011)
- Guidelines on rights in states of emergency or disaster (2023)

The texts the recommendations cite are matched by name. The General Comment matches were checked one by one: all refer to the Commission's own General Comments, not those of UN treaty bodies.

## Country tags

1,936 country tags were checked against the text of their documents. Two were wrong and are removed: the virtual 68th and 69th Ordinary Sessions were tagged The Gambia. The other tags not found in the text were spelling variants (Zaire, Swaziland, French names) or very short pages with no text to check, which keep the Commission's own tag.

## Known limits

- Recommendations are read by software. A hand-checked sample before this pass found about 85% real and correctly attributed. The filters added in this pass remove the most common failures, but some misfiled items will remain.
- A recommendation is filed under the themes its own wording deals with. Some sit under a theme they only touch on.
- One document has no readable text: the second concluding observations on The Gambia (26 pages).
