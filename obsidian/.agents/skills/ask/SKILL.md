---
name: ask
description: Odpoví na otázku z pojmů v secondbrain. Jen když člověk napíše /ask.
---
# /ask

1. Otázka je text za `/ask`. Když tam žádný není, napiš „Na co se chceš zeptat?“ a počkej.
2. Najdi pojmy: `python secondbrain/scripts/brain.py find slovo1 slovo2 --json`, bez koncovek, i synonyma a zkratky. Když nic nenajde, zkus to jednou s jinými slovy.
3. Otevři jen pojmy potřebné k odpovědi, obvykle do 5. Když chybí článek řetězu, jdi po `## Souvislosti`. Dohromady nejvýš 15 souborů.
4. Odpověz jen z nich, stručně a s důvody. Za každé tvrzení dej odkaz na pojem `[[…]]`, na konec `Zdroje:` s odkazy `[[Škola/…]]` z těch pojmů.
5. Pojem se `status: conflict`: uveď obě verze a připomeň `/resolve`.
6. Co v pojmech není, řekni rovnou: „Tohle v pojmech nemám.“ Nedoplňuj to z vlastních znalostí. Školní zápisky otevři, jen když to člověk výslovně chce.

Nic nezapisuj a nespouštěj žádný jiný příkaz.
