# Ilokano text to check with a native speaker

The bot shows these to farmers, so please check them before demo/deployment.

## New strings (drafts, `nlp/data/intents.json`)
- `nutrient_advice.*.M.il` / `*.H.il`, e.g. "Umanay ti Nitrogen (Medium): ituloy laeng ti compost."
- `templates.*.il` (scan header/footer, no-scan message, fallback, glossary)
- `soil_description.*.il` (soil colour descriptions, e.g. "Nangisit-ngisit daytoy ngem ti…",
  "Dumuyaw ti marisna…", "Kasla dumapo ti marisna…")
- `describe_soil` Ilokano patterns ("Iladawan ti dagak", "Kitaem man ti dagak")
- `my_scan_result` Ilokano patterns ("Ilawlawag ti resulta ti dagak", "Nasayaat kadi ti dagak?")

## Existing responses that look machine-translated
- `ai_process`: "Agsardeng iti SVM para iti maris…": *agsardeng* usually means "to stop".
- `npk_levels`: "Ti '1' ket Medium (saan a nabayag)": *nabayag* means "long (time)";
  probably intended *umanay* (enough).
- `fertilizer_guidance` / `nutrient_advice.N.L`: "agmula iti mga legumes": *mga* is
  Filipino; the Ilokano plural marker is *dagiti*.
- `scanning_method`: "nadutokan a pinalawag a papel": unclear phrase.
- `ai_limitations`: "SAAN a pinalawag nga mangsukisok iti chemicallab test",
  "kinatkal ti camera", "mang-affected": unclear phrasing and typos.

## Lexicon
Every row in `lexicon/soil_lexicon.csv` is `draft`; prioritise rows with `source=author seed`.
