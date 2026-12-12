# AgriBot evaluation

Held-out test set: 54 utterances (`nlp/data/test_set.csv`): real user queries from `unanswered.csv` plus author-written paraphrases in English, Ilokano and Filipino. None of them appear in the training patterns. The paraphrases were written by the v2 developer, so treat this as a sanity check; replace them with native-speaker questions as they come in. Confidence thresholds (0.45 / margin 0.15) were fixed before testing.

| System | Overall | existing intents | new capability | out-of-scope (reject) |
|---|---|---|---|---|
| v1: word BoW + MLP (original) | 20/54 (37%) | 14/37 | 0/11 | 6/6 |
| v2: char+word TF-IDF + LR | 30/54 (56%) | 15/37 | 10/11 | 5/6 |
| v2 + lexicon normalization | 31/54 (57%) | 16/37 | 10/11 | 5/6 |
| v2 + normalization + augmentation | 37/54 (69%) | 22/37 | 11/11 | 4/6 |

## Remaining errors (v2 + normalization + augmentation)

- 'how do they know the npk of its low?': expected npk_levels, got none
- 'anya usarek no awan ti phosporus ko': expected fertilizer_guidance, got explain_npk
- 'anya mabalin ko nga usaren nu awan ti bone meal': expected fertilizer_guidance, got none
- 'Magandang umaga': expected greeting, got none
- 'how reliable are the predictions': expected ai_accuracy, got none
- 'Kasanu ti kinatama ti AI?': expected ai_accuracy, got ai_process
- 'Paano kunan ng litrato ang lupa': expected scanning_method, got none
- 'my soil is very dark is that good': expected soil_color_dark, got my_scan_result
- 'pulang lupa ano ibig sabihin': expected soil_color_red, got none
- 'what should I put if my nitrogen is low': expected fertilizer_guidance, got none
- 'Ania ti abono nga usarek?': expected fertilizer_guidance, got none
- 'what does 0 mean in the result': expected npk_levels, got none
- 'anong algorithm ang ginamit': expected ai_process, got none
- 'does lighter soil have less nutrients': expected color_correlation, got none
- 'Pwede bang hindi na mag lab test?': expected ai_limitations, got none
- "what's the weather tomorrow": expected none, got ai_process
- 'tell me a joke': expected none, got describe_soil
