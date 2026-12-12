# Soil / Agriculture Lexicon (CAR)

`soil_lexicon.csv` is a concept-based multilingual lexicon: one row per concept, one
column per language. The chatbot uses it for normalization, language detection,
glossary answers ("what is apit?") and code-switching augmentation. Retrain the
chatbot after editing it.

| Column | Meaning |
|---|---|
| concept_id | Stable ID (C001…). `C1xx` = function words used only for normalization |
| category | soil, color, nutrient, level, fertilizer, plant, farm, scan, ai, function |
| en / il / fil | English, Ilokano, Filipino headword |
| il_variants | Ilokano spelling variants and inflected forms, `|`-separated (e.g. `agapit|panagapit`). Each is mapped to the `il` headword |
| kne / ibl | Kankanaey / Ibaloi headword (empty: needs a native speaker) |
| pos | Part of speech of the headword |
| definition_en | Short plain-language definition shown by the glossary |
| source | Where the entry came from: `intents corpus`, `user log`, `thesis`, `author seed`, an informant ID, or a document |
| status | `draft` until checked by a native speaker, then `validated` |

## Annotation guidelines

1. One concept per row; put synonyms and spelling variants in `il_variants`, not new rows.
2. Use the most common spelling in your informants' usage as the headword.
3. Record the informant or document in `source` (e.g. `informant:LT-03`, `BSU leaflet 2019`).
4. Set `status=validated` only after a second native speaker agrees. Track agreement on a
   sample to report inter-annotator agreement in the paper.
5. Add new candidate words from `python nlp/scripts/lexicon_candidates.py` (writes `candidates.csv`).

All current entries are `draft`. Ilokano entries marked `author seed` were written without
an informant and must be checked first.
