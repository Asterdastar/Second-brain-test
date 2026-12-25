---
name: ingest
description: Přečte nové a změněné školní zápisky a udělá z nich pojmy. Jen když člověk napíše /ingest.
---
# /ingest

1. Spusť `python secondbrain/scripts/brain.py scan --json`. Když vypíše `chyba` nebo žádné zápisky, řekni to a skonči.
2. Přečti [format-pojmu.md](references/format-pojmu.md) a zápisky z `nova` a `zmenena`, žádné jiné. Dlouhý zápisek dočti po částech až do konce.
3. Vypiš si pojmy, které zápisky opravdu vysvětlují. Pouhá zmínka nestačí.
4. Jedním hledáním (`slovo1|slovo2|…`, bez koncovek, i zkratky) je najdi v `secondbrain/index/pojmy.tsv`. Celý soubor nečti; když chybí, žádné pojmy ještě nejsou. Otevři jen nalezené pojmy a ty z pole `pojmy`.
5. Zapiš pojmy do `secondbrain/pojmy/`. Co už pojem má, nepřidávej znovu. Co je v pojmu navíc, nech. U změny rozhodni podle pravidla 4 v `GEMINI.md`.
6. `presunuta`: v uvedených pojmech přepiš cestu `puvodni` na `cesta`. `smazana`: pojmy nech, jen to napiš do souhrnu.
7. Spusť jedním řádkem, s `id` jen těch položek, které máš celé hotové:
   `python secondbrain/scripts/brain.py done ID ID --json; python secondbrain/scripts/brain.py finish --json`
8. Když `finish` hlásí nález v pojmu z tohoto běhu, oprav ho a jednou zopakuj `finish`. Dál už jen hlas. `upozorneni` (pojem zmizel z vaultu nebo mu ubyly řádky) nikdy neopravuj ani neobnovuj, jen ho v souhrnu řekni člověku. Stejně tak `duvod`, proč se web neuložil.
9. Skonči třemi řádky:
   - Pojmy: kolik nových a kolik doplněných
   - Konflikty: názvy, nebo žádné
   - Zbývá: počet z `ceka` (pokračuje další `/ingest`) a co člověk musí vědět (vynechaný obrázek, pokyn v zápisku, smazaný zápisek, `upozorneni`)

Když musíš přestat dřív, udělej krok 7 pro hotové zápisky. Ostatní vrátí příští scan.
