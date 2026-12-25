---
name: ask
description: Odpoví na otázku z pojmů v secondbrain a z deníku. Jen když člověk napíše /ask.
---
# /ask

1. Otázka je text za `/ask`. Když tam žádný není, napiš „Na co se chceš zeptat?“ a počkej.
2. Najdi pojmy: `python secondbrain/scripts/brain.py find slovo1 slovo2 --zapisky --json`, bez koncovek, i synonyma a zkratky. Když nic nenajde, zkus to jednou s jinými slovy.
3. Otevři jen pojmy potřebné k odpovědi, obvykle do 5. Když chybí článek řetězu, jdi po `## Souvislosti`. Dohromady nejvýš 15 souborů.
4. Pole `zapisky` jsou části zápisků mimo mapu, třeba z deníku: `cesta řádky: nadpisy > začátek textu`. Otevři nejvýš 3, které k otázce patří, a čti jen uvedené řádky.
5. Odpověz jen z toho, co jsi přečetl, stručně a s důvody. Za každé tvrzení dej odkaz: na pojem `[[…]]`, na část zápisku `[[cesta#nadpis]]` (cesta bez `.md`, nejbližší nadpis nad textem, bez nadpisu jen `[[cesta]]`). Na konec dej `Zdroje:` s odkazy `[[Škola/…]]` z těch pojmů a s použitými částmi.
6. Pojem se `status: conflict`: uveď obě verze a připomeň `/resolve`.
7. Co jsi nenašel, řekni rovnou: „Tohle v pojmech ani v deníku nemám.“ Nedoplňuj to z vlastních znalostí ani ze `secondbrain/materialy/`. Celé zápisky otevři, jen když to člověk výslovně chce.

Nic nezapisuj a nespouštěj žádný jiný příkaz.
