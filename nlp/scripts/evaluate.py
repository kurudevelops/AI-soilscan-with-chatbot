"""Compare the original chatbot (v1) with the new pipeline on nlp/data/test_set.csv.

    python nlp/scripts/evaluate.py   -> prints a table and writes nlp/reports/eval.md

Each test item expects an intent tag, "glossary" (lexicon lookup), or "none" (should be
rejected with the fallback). A system is correct when its final decision matches.
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.neural_network import MLPClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agribot.engine import INTENTS_JSON, NLP_DIR, ChatEngine  # noqa: E402
from agribot.lexicon import Lexicon  # noqa: E402
from agribot.training import augment, build_pipeline, load_corpus  # noqa: E402

LEGACY = NLP_DIR / "data" / "legacy" / "intents_v1.json"
TEST = NLP_DIR / "data" / "test_set.csv"
MERGED = {"ai_accuracy_detailed": "ai_accuracy", "limitations_disclaimer": "ai_limitations",
          "ai_stack_model": "ai_process"}  # v1 tags that were merged in v2


class V1Baseline:
    """Re-creation of the original bot: word bag-of-words + 2x64 MLP, conf 0.75 / margin 0.25.
    (sklearn MLP instead of PyTorch, regex tokens instead of NLTK; same design.)"""
    STOP = {"ti", "a", "iti", "ken", "nga", "ket", "kadagiti", "ni", "dagiti", "idi", "ang", "mga",
            "ng", "sa", "at", "ay", "na", "pa", "ba", "is", "are", "the", "of"}

    def _tok(self, s):
        return [w for w in re.findall(r"\w+", s.lower()) if w not in self.STOP]

    def __init__(self):
        samples = load_corpus(LEGACY)
        self.vocab = sorted({w for p, _ in samples for w in self._tok(p)})
        X = np.array([self._bow(p) for p, _ in samples])
        self.clf = MLPClassifier((64, 64), max_iter=500, random_state=42).fit(X, [t for _, t in samples])

    def _bow(self, s):
        toks = set(self._tok(s))
        return np.array([w in toks for w in self.vocab], dtype=np.float32)

    def decide(self, text):
        x = self._bow(text)
        if x.sum() == 0:
            return "none"
        p = self.clf.predict_proba([x])[0]
        o = p.argsort()[::-1]
        if p[o[0]] < 0.75 or p[o[0]] - p[o[1]] < 0.25:
            return "none"
        tag = self.clf.classes_[o[0]]
        return MERGED.get(tag, tag)


def engine_decider(pipeline, use_norm, lex):
    eng = ChatEngine(pipeline=pipeline, lexicon=lex, use_normalization=use_norm, log_path=None)
    return lambda text: eng.reply(text, scan={"N": "L", "P": "M", "K": "H"})["intent"] or "none"


def main():
    lex = Lexicon()
    tests = list(csv.DictReader(open(TEST, encoding="utf-8")))
    base = load_corpus(INTENTS_JSON)
    aug = augment(base, lex)

    def fit(samples, norm):
        prep = lex.normalize if norm else str.lower
        return build_pipeline().fit([prep(t) for t, _ in samples], [y for _, y in samples])

    systems = {
        "v1: word BoW + MLP (original)": V1Baseline().decide,
        "v2: char+word TF-IDF + LR": engine_decider(fit(base, False), False, lex),
        "v2 + lexicon normalization": engine_decider(fit(base, True), True, lex),
        "v2 + normalization + augmentation": engine_decider(fit(aug, True), True, lex),
    }

    def group(r):
        if r["expected"] == "none":
            return "out-of-scope (reject)"
        if r["expected"] in ("glossary", "my_scan_result", "describe_soil"):
            return "new capability"
        return "existing intents"

    groups = ["existing intents", "new capability", "out-of-scope (reject)"]
    lines = ["| System | Overall | " + " | ".join(groups) + " |", "|---|---|" + "---|" * len(groups)]
    misses = {}
    for name, decide in systems.items():
        hit, tot = defaultdict(int), defaultdict(int)
        misses[name] = []
        for r in tests:
            got = decide(r["text"])
            g = group(r)
            tot[g] += 1
            hit[g] += got == r["expected"]
            if got != r["expected"]:
                misses[name].append(f"{r['text']!r}: expected {r['expected']}, got {got}")
        n = sum(hit.values())
        cells = [f"{hit[g]}/{tot[g]}" for g in groups]
        lines.append(f"| {name} | {n}/{len(tests)} ({n / len(tests):.0%}) | " + " | ".join(cells) + " |")

    final = list(systems)[-1]
    report = "\n".join([
        "# AgriBot evaluation", "",
        f"Held-out test set: {len(tests)} utterances (`nlp/data/test_set.csv`): real user queries "
        "from `unanswered.csv` plus author-written paraphrases in English, Ilokano and Filipino. "
        "None of them appear in the training patterns. The paraphrases were written by the v2 "
        "developer, so treat this as a sanity check; replace them with native-speaker questions "
        "as they come in. Confidence thresholds (0.45 / margin 0.15) were fixed before testing.", "",
        *lines, "",
        f"## Remaining errors ({final})", "",
        *[f"- {m}" for m in misses[final]], "",
    ])
    (NLP_DIR / "reports").mkdir(exist_ok=True)
    (NLP_DIR / "reports" / "eval.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
