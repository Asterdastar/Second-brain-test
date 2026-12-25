---
name: make
description: Vytvoří z pojmů jeden materiál k učení (souhrn, kartičky, příklady). Jen když člověk napíše /make.
---
# /make

1. Zadání je text za `/make`. Když tam žádný není, napiš „Co mám vytvořit a o čem?“ a počkej.
2. Najdi pojmy: `python secondbrain/scripts/brain.py find slovo1 slovo2 --material --json`, bez koncovek, i synonyma a zkratky. Když nic nenajde, zkus to jednou s jinými slovy.
3. Jen když člověk chce i deník, přidej k příkazu `--zapisky`. Z pole `zapisky` otevři nejvýš 3 části a čti jen uvedené řádky.
4. Otevři jen pojmy k zadání, nejvýš 15.
5. Když v tom, co jsi přečetl, téma není, řekni „Tohle v pojmech nemám.“, nic nezapisuj a skonči. Když chybí jen část, vynech ji.
6. Zapiš jeden nový soubor. Cesta je `soubor` z kroku 2 (datum a číslo), mezera, krátké téma bez znaků `# ^ [ ] | / \ : * ? " < >` a `.md`: `secondbrain/materialy/2026-12-25 1 Enzymy.md`. Složku si nevypisuj a nic nepřepisuj.
   - Fakta a vzorce jen z toho, co jsi přečetl, nic z vlastních znalostí.
   - Úlohy i čísla v nich si vymyslet můžeš. Ke každé takové napiš `(vymyšleno)`.
   - Pojem se `status: conflict`: uveď obě verze.
   - Na konec dej `Zdroje:` s odkazy `[[pojem]]` a `[[cesta#nadpis]]`.
7. Řekni, kde soubor je a co v pojmech chybělo.

Jinam nic nezapisuj a nespouštěj žádný jiný příkaz.
