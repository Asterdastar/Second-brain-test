---
name: resolve
description: Projde s člověkem rozpory mezi zápisky a zapíše jeho volbu. Jen když člověk napíše /resolve.
---
# /resolve

1. Spusť `python secondbrain/scripts/brain.py scan --limit 1 --json`, jen kvůli záloze, výpisu si nevšímej. Pak přečti `secondbrain/index/konflikty.md`. Otevřené jsou řádky bez `[x]`. Když soubor chybí nebo žádné nejsou, řekni to a skonči.
2. Otevři jen pojem z prvního otevřeného řádku a ukaž:
   - **A** a její zdroj
   - **B** a její zdroj
   - doporučení a důvod
3. Zeptej se: „A, B, vlastní znění, nebo přeskočit?“ a počkej. Dokud člověk neodpoví, nic neměň.
4. Po volbě uprav pojem:
   - vybrané znění dej tam, kde je sporný údaj
   - smaž callout `Rozpor` a nastav `status: ok`
   - v `## Zdroje` uveď oba zdroje, k neplatnému připiš `(neplatí: co přesně)`
5. V `konflikty.md` změň začátek řádku `- [[` na `- [x] [[`. Přeskočený řádek nech být.
6. Pokračuj dalším řádkem od kroku 2.
7. Na konci, když se něco změnilo, spusť jednou `python secondbrain/scripts/brain.py finish --json`. `upozorneni` (pojem zmizel, ubyly mu řádky, chybí obrázek) a `duvod` neopravuj, jen je opiš. Řekni, co je rozhodnuto, co zbývá a ve kterém školním zápisku si má člověk chybu opravit sám.
