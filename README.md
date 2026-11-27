# African Standards

Leading with human rights standards for the continent.

An independent documentary tribute to the African Commission on Human and Peoples' Rights (ACHPR). It indexes the Commission's public documentation and puts its standard-setting work first: the guidelines, general comments, declarations and principles it has adopted since 1989, and the recommendations it has addressed to states, the African Union and others, read from the full text of its documents.

This is not an official ACHPR or African Union site. Every entry links back to the Commission's own page or PDF on achpr.au.int, or to the ACHPR Digital Library (built with HURIDOCS), which remain the authoritative sources.

## What is here

- `src/index.html`, `app.js` and `app.css`: the site itself. It's one app that draws each view in the browser from the data files.
- `index.html` and the folders `states/`, `sessions/`, `standards/`, `topics/`, `themes/`, `types/`, `mechanisms/`, `explore/`, `about/`, `gaps/`, `inventory/` and `missing/`: every view saved as its own page, so each one has a real address (for example `/states/kenya/`) that search engines, link previews and people can use. They're generated: don't edit them by hand. `sitemap.xml` lists them all.
- `library.js` / `library.json`: the index of 4,194 documents and pages: types, states, sessions, mechanisms, topics, themes, venues and the inventory.
- `standards.js` / `standards.json`: the standard-setting data: recommendations with addressees, states named, texts cited and themes, plus the 33 adopted standards with checked adoption years.
- `africa.js` / `africa.json`: the map outlines. `flags/`: state flags.
- The **Documentation gaps** page (`#missing`, linked in the footer) lists what the record should hold and does not, for the Commission's archive: items named in the activity reports but not online, pages on achpr.au.int with no document attached, unreadable files and addresses that returned an error. It downloads as one CSV.
- `inventory.csv`: activity-report items checked against what is published online.
- `pipeline/`: the Python and Node scripts used to tag documents and extract recommendations, with a [guide to what each one does](pipeline/README.md). The scraped texts themselves are not in the repository.
- `INTEGRITY.md`: the data checks and what they found.
- `CITATION.cff`: how to cite the data.

## Updating the pages

After changing `src/index.html`, `app.js`, `app.css` or the data files, regenerate the saved pages:

```
pip install playwright && python3 -m playwright install chromium
python3 pipeline/prerender.py
```

It opens the app in headless Chrome, visits every view reachable by a link (404 at the moment), saves each one with its own title, description and canonical address, and rewrites `sitemap.xml` and `robots.txt`. Old links in the form `africanstandards.org/#c-KE` still work: the app moves them to the new address.

## Hosting

Static files only, nothing to build on the server. Hosted on Cloudflare Pages: framework preset "None", build command empty, build output directory `/` (the repository root). The custom domain africanstandards.org is set in the Pages project under Custom domains. Keep the site without a `404.html`: Cloudflare then sends any unknown address to the app, which says the entry is not in the record.

## Who made this, and licence

Made by Daniele D'Esposito, November 2026, in support of the African Commission on Human and Peoples' Rights. I'm happy to hand the site, its data and this source code over to the ACHPR at any time.

Until then it is in the public domain:

- **Code** (`index.html`, `pipeline/`): the Unlicense, see `LICENSE`.
- **Data** (`library.*`, `standards.*`, `inventory.csv`, `africa.*`): the index, tags, extracted recommendations and checks are dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The Commission's own documents, which every entry links to, remain the Commission's.

Contact: daniel.desposito@gmail.com
