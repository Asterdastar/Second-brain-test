# Site check

    node tests/site/check.mjs --root .

GitHub runs this before every publishing (`.github/workflows/site.yml`): a broken upload stays off the web and the old version stays on. It needs Node 24 and an installed Chrome or Edge. `--map <vault>/secondbrain/mapa.html` checks the private map instead, opened from the disk like by a double click. It ends with 0 when all three points are fine, otherwise with 1:

1. The page is whole and starts without an error.
2. The map shows as many concepts as `data.json` has and reports no unreadable file.
3. The map comes to rest, the search finds a concept by its title, and its card opens with text.

Not checked: looks, phones, every single card, links, pictures, and anything from the internet (fonts, formulas, AI search).
