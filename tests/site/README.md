# Site check

    node tests/site/check.mjs --root .

GitHub runs this before every publishing (`.github/workflows/site.yml`): a broken upload stays off the web and the old version stays on. It needs Node 24 and an installed Chrome or Edge. It ends with 0 when all three points are fine, otherwise with 1:

1. `index.html` is whole and starts without an error.
2. The map shows as many concepts as `secondbrain/index/manifest.json` lists (or `data.json` when it lists none) and reports no unreadable file.
3. The map comes to rest, the search finds a concept by its title, and its card opens with text.

Not checked: looks, phones, every single card, links, pictures, and anything from the internet (fonts, formulas, AI search).
