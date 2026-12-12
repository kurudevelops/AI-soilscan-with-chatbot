# AgriBot: approach and dataset plan

## What was wrong with v1
- **Label conflicts.** `ai_accuracy` and `ai_accuracy_detailed` shared 6 identical patterns,
  `ai_limitations` and `limitations_disclaimer` shared 3, and `ai_process` and `ai_stack_model`
  overlapped. The model could not separate them, so it failed the margin check on its own
  training sentences ("What is the process of the AI?" was logged as unanswered). These
  were merged (15 → 12 intents, plus the new `my_scan_result`).
- **Exact word matching.** A bag of whole words cannot match Ilokano affixed or
  respelled forms (*anya/ania*, *nu/no*, *usarek/usaren*, *phosporus*).
- **Tiny data, unreliable evaluation.** 128 patterns, with an 80/20 split that leaked
  duplicates across train and validation.

## Approach chosen (v2)
1. **Lexicon normalization**: variants and inflections map to the headword (`lexicon.py`).
2. **Character 2–5-gram + word 1–2-gram TF-IDF → logistic regression**: robust to
   morphology and spelling, trains in seconds, explainable, and suited to small data.
3. **Lexicon glossary**: "what is / ania ti / ano ang <term>" answers from the lexicon.
4. **Scan-aware answers**: the app sends N/P/K; `my_scan_result` and `fertilizer_guidance`
   build the reply per nutrient.
5. **Language auto-detection**: reply in the language of the question.
6. **Code-switching augmentation**: swaps lexicon terms across EN/IL/FIL (training only).
7. **Soil description**: the scan returns the soil's median CIELAB colour; `describe_soil`
   turns it into a colour name and an interpretation, ranked against the 1,529 training
   photos (darkness → organic matter, red → iron oxides, yellow → stays moist, grey →
   poor drainage). These are rule-based rules of thumb, not a trained model.

### Next: identifying soil texture/type
A photo-colour description cannot tell sand, loam and clay apart. To add it, label each
physical sample with its texture (a jar/sedimentation test, or the lab's texture class),
attach that label to its photos, and train a classifier on the existing 79 colour+texture
features the same way as the NPK stack. Report it only once it beats a majority-class
baseline on held-out samples.

Results are in `nlp/reports/eval.md` (51-item held-out test set). In short: v1 got 39% and
v2 with augmentation gets 71%. Normalization alone made no measurable difference on this
test set; augmentation and the dataset clean-up did. **The remaining errors are mostly
paraphrases the bot has never seen, so more data is the main lever now.**

### Alternatives considered
| Approach | Pros | Cons | When |
|---|---|---|---|
| Multilingual sentence embeddings (e.g. LaBSE, multilingual MiniLM) + nearest example | Generalises to unseen English/Filipino paraphrases | Large model on the server; Ilokano coverage must be tested | Try once you have ~30+ patterns/intent; compare with `evaluate.py` |
| LLM + retrieval over the FAQ/lexicon | Fluent, open-ended | Can invent fertilizer advice; needs internet and paid API; weak Ilokano generation; adds nothing to the lexicon goal | Not recommended for this course output |
| Fine-tuned transformer classifier | Strong with enough data | Needs hundreds of examples per intent | Later |

## Growing the dataset (in order of value)
1. **Real-user loop (implemented).** Every fallback is logged → `triage_unanswered.py` → label →
   merge → retrain. Send about 1 in 4 real questions to the test set.
2. **Elicitation from native speakers.** Run a form or interview session with farmers or
   students in your CAR partner community: for each intent, describe the situation and ask
   "How would you ask this?" Ten speakers × 5 paraphrases × 13 intents ≈ 650 patterns.
   Record speaker ID and language. If you recruit Kankanaey/Ibaloi speakers, this also fills
   the `kne`/`ibl` lexicon columns that the course brief asks for.
3. **Double annotation.** Have two people label a sample of the new data and report Cohen's
   kappa in the paper.
4. **Machine translation + post-editing.** Translate English patterns to Ilokano with
   NLLB-200 or Google Translate, and have a native speaker correct every sentence before use.
5. **Corpus mining for the lexicon.** Collect Ilokano agricultural texts (DA-CAR / ATI / BSU
   extension materials, transcribed interviews) and run `lexicon_candidates.py` over them.
   Use them to extract vocabulary only, not to republish their text, and check the licence.
6. **New intents from real questions** (pH/lime, erosion, highland crops such as cabbage,
   potato and carrots). Each needs at least 10 patterns, and EN/IL responses checked by an
   agriculturist, because fertilizer advice is high-stakes.
7. **Out-of-scope class.** About 50 off-topic questions (weather, prices, jokes) labelled
   `out_of_scope` to improve rejection.

Rules: augmentation goes into training only; never edit the test set to fit the model;
report accuracy per language as the data grows.
