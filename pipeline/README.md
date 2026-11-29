# Pipeline

These are the scripts that built the data files at the root of the repository. They're kept as a record of how every tag, date and recommendation was produced, so anyone can check the method.

Apart from `prerender.py`, they won't run from this repository alone. They ran in a working folder laid out like this:

```
site/      this repository (library.json, standards.json, index.html...)
raw/       pages and listings scraped from achpr.au.int
text/      page bodies and the full text of every PDF
uwazi/     records from the ACHPR Digital Library (Uwazi)
audit/     outputs of the checks
```

The scraped pages and PDF texts aren't published here because they are the Commission's own documents. Every entry in `library.json` links to its original on achpr.au.int, so the texts can be fetched again from there.

## Order

**1. Collect**
- `save.py`: saves one page of an Apify dataset export to a JSON file
- `grab.py`: merges Apify PDF-text exports into `text/fullpdf/store.json`
- `build_fulltext.py`: joins each document's page body and PDF text, English first

**2. Build the library**
- `build_data.py`: builds `library.json` from the scraped listings: documents, types, states, sessions, mechanisms
- `tagger.py`: the full-text tagger. It finds the states a document concerns, the venue and the themes, with evidence
- `apply_v2.py`: applies the tagger to every document
- `venue.py`: separates the state where a meeting was held from the states it concerns
- `themes.py` and `topics_v2.py`: themes and topics, combining the Commission's own tags with ones found in the text
- `uwazi_match.py`, `uwazi_match2.py` and `add_uwazi.py`: match records in the ACHPR Digital Library and add the documents missing from achpr.au.int
- `doc_year.py`: picks the best-evidence year for each document (the rules are in INTEGRITY.md)
- `inventory.py`: checks what the activity reports say exists against what is online (`inventory.json`, published as `inventory.csv`)

**3. Standards and recommendations**
- `standards.py`: extracts the recommendations from the full texts: who is asked to do what, and which standards they cite
- `ligfix.py`: repairs words broken by missing ligatures in badly converted PDFs
- `build_standards.py`: writes `standards.json` and `standards.js`

**4. Map and share image**
- `map.mjs`: draws the Africa outlines in `africa.json` from world-atlas
- `og-image.html`: the design the share image `og.png` was made from

**5. Pages**
- `prerender.py`: saves every view of the site as its own HTML page and writes the sitemap. This one does run from the repository alone; see the main README

**6. Caselaw** (africanstandards.org/caselaw)
- `caselaw_extract.py`: splits the 411 decisions on communications into their numbered paragraphs, finds citations of other communications (with paragraph pinpoints) and of African instruments, and reads the violations found in each operative part
- `caselaw_build.py`: writes the decision pages, the library, the Charter and instrument pages, the five theme pages, the citation map and the most cited provisions
- `caselaw_check.py`: checks that every internal link resolves, that every quotation appears word for word in a source text, and that citation buttons point to the right decision

**7. Checks**
- `integrity.py`: checks every recommendation word for word against its source, plus duplicates, dates, states and citations
- `sessions_check.py`: checks session dates against how the documents cite them
- `layout_audit.py`: opens every route at phone and desktop widths and reports layout errors
- `smoke.cjs` to `smoke6.cjs` and `mapshot.cjs`: quick tests that loaded an earlier, single-file version of the site in jsdom and checked that each view rendered

The results of the checks are written up in [`INTEGRITY.md`](../INTEGRITY.md).
