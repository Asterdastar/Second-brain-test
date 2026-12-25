---
name: ingest
description: Přečte nové a změněné školní zápisky a udělá z nich pojmy. Jen když člověk napíše /ingest.
---
# /ingest

1. Spusť `python secondbrain/scripts/brain.py scan --json`. Když vypíše `chyba` nebo žádné zápisky, řekni to a skonči.
2. Přečti [format-pojmu.md](references/format-pojmu.md) a zápisky z `nova` a `zmenena`, žádné jiné. Čti po částech až do řádku `radku`. Když má zápisek `radky`, čti jen je a hlavičku, zbytek je hotový (prázdné: jen něco ubylo, nech to).
3. Vypiš si všechny pojmy, které zápisky opravdu vysvětlují, nadpis po nadpisu. Pouhá zmínka nestačí.
4. Zjisti, které už existují: `python secondbrain/scripts/brain.py find slovo1 slovo2 --json`, všechna slova najednou, bez koncovek, i zkratky. Otevři jen nalezené pojmy a ty z pole `pojmy`.
5. Zapiš pojmy do `secondbrain/pojmy/`. Co už pojem má, nepřidávej znovu. Co je v pojmu navíc, nech. U změny rozhodni podle pravidla 4 v `GEMINI.md`.
6. `presunuta`: v uvedených pojmech přepiš cestu `puvodni` na `cesta`. `smazana`: pojmy nech, jen to napiš do souhrnu.
7. Spusť jeden příkaz, s `id` jen těch položek, které máš celé hotové:
   `python secondbrain/scripts/brain.py finish ID ID --json`
8. Když `finish` vypíše `chybi`, ještě nejsi hotový. Jen nadpis = chybí celá část pod ním. Látku (i rok z osy, číslo z grafu, `![[kresbu]]`) teď dopiš do pojmu i se zdrojem, i když je starší. Vynech jen pokyny.
9. Oprav i nálezy v pojmech z tohoto běhu a jednou zopakuj `finish` se stejnými `id`. Dál už jen hlas. `upozorneni` nikdy neopravuj ani neobnovuj, jen ho v souhrnu řekni člověku. Stejně tak `duvod`, proč se mapa neuložila.
10. Skonči čtyřmi řádky:
   - Pojmy: kolik nových a kolik doplněných
   - Konflikty: názvy, nebo žádné
   - Chybí: kolik řádků zbylo (v `secondbrain/index/chybi.md`)
   - Zbývá: počet z `ceka` (pokračuje další `/ingest`) a co člověk musí vědět (pokyn v zápisku, smazaný zápisek, `upozorneni`)

Když musíš přestat dřív, udělej krok 7 pro hotové zápisky. Ostatní vrátí příští scan.
