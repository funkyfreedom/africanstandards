# African Standards

Leading with human rights standards for the continent.

An independent documentary tribute to the African Commission on Human and Peoples' Rights (ACHPR). It indexes the Commission's public documentation and puts its standard-setting work first: the guidelines, general comments, declarations and principles it has adopted since 1989, and the recommendations it has addressed to states, the African Union and others, read from the full text of its documents.

This is not an official ACHPR or African Union site. Every entry links back to the Commission's own page or PDF on achpr.au.int, or to the ACHPR Digital Library (built with HURIDOCS), which remain the authoritative sources.

## What is here

- `index.html`: the whole site, a single static page with hash routes (no build step).
- `library.js` / `library.json`: the index of 4,194 documents and pages: types, states, sessions, mechanisms, topics, themes, venues and the inventory.
- `standards.js` / `standards.json`: the standard-setting data: recommendations with addressees, states named, texts cited and themes, plus the 33 adopted standards with checked adoption years.
- `africa.js` / `africa.json`: the map outlines. `flags/`: state flags.
- The **Documentation gaps** page (`#missing`, linked in the footer) lists what the record should hold and does not, for the Commission's archive: items named in the activity reports but not online, pages on achpr.au.int with no document attached, unreadable files and addresses that returned an error. It downloads as one CSV.
- `inventory.csv`: activity-report items checked against what is published online.
- `pipeline/`: the Python and Node scripts used to tag documents and extract recommendations, with a [guide to what each one does](pipeline/README.md). The scraped texts themselves are not in the repository.
- `INTEGRITY.md`: the data checks and what they found.
- `CITATION.cff`: how to cite the data.

## Hosting

Static files only, no build step. Hosted on Cloudflare Pages: framework preset "None", build command empty, build output directory `/` (the repository root). The custom domain africanstandards.org is set in the Pages project under Custom domains.

## Who made this, and licence

Made by Daniele D'Esposito, November 2026, in support of the African Commission on Human and Peoples' Rights. I'm happy to hand the site, its data and this source code over to the ACHPR at any time.

Until then it is in the public domain:

- **Code** (`index.html`, `pipeline/`): the Unlicense, see `LICENSE`.
- **Data** (`library.*`, `standards.*`, `inventory.csv`, `africa.*`): the index, tags, extracted recommendations and checks are dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The Commission's own documents, which every entry links to, remain the Commission's.

Contact: daniel.desposito@gmail.com
