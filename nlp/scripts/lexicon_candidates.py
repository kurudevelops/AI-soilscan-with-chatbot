"""Corpus-based lexicon building: list Ilokano words that are not yet in the lexicon.

    python nlp/scripts/lexicon_candidates.py                       # intents + unanswered log
    python nlp/scripts/lexicon_candidates.py corpus/*.txt          # plus extra text files

Extra corpus ideas: transcribed farmer interviews, DA/ATI/BSU Ilokano extension leaflets
(check their licence), your own translated FAQ. One sentence per line.
Writes nlp/lexicon/candidates.csv (word, frequency, example). Annotators add the real
terms to soil_lexicon.csv with their gloss, variants and source.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agribot.engine import INTENTS_JSON, NLP_DIR, UNANSWERED_CSV  # noqa: E402
from agribot.lexicon import IL_MARKERS, Lexicon, tokenize  # noqa: E402
from agribot.training import load_corpus  # noqa: E402

lex = Lexicon()
sentences = [p for p, _ in load_corpus(INTENTS_JSON)]
sentences += [r["text"] for r in csv.DictReader(open(UNANSWERED_CSV, encoding="utf-8"))]
for path in sys.argv[1:]:
    sentences += [ln.strip() for ln in open(path, encoding="utf-8") if ln.strip()]

known = set(lex.index) | set(lex.variant_map) | IL_MARKERS | {r["il"].lower() for r in lex.rows}
freq, example = Counter(), {}
for s in sentences:
    if lex.detect_lang(s) != "il":
        continue
    for t in tokenize(s):
        if t not in known and len(t) > 2 and not t.isdigit():
            freq[t] += 1
            example.setdefault(t, s)

out = NLP_DIR / "lexicon" / "candidates.csv"
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["word", "frequency", "example"])
    for word, n in freq.most_common():
        w.writerow([word, n, example[word]])
print(f"{len(freq)} candidate words -> {out}")
