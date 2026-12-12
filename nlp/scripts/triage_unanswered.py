"""Turn real user questions the bot failed on into new labelled data.

1. python nlp/scripts/triage_unanswered.py
   -> writes nlp/data/to_label.csv with the model's top-2 guesses for each logged question.
2. Annotators fill two columns:
     label : the correct intent tag (leave blank to skip; tag must exist in intents.json)
     split : "train" (add as a training pattern) or "test" (add to test_set.csv)
   Tip: send roughly 1 in 4 real questions to "test" so the test set keeps growing too.
3. python nlp/scripts/triage_unanswered.py --merge
   -> appends labelled rows to intents.json / test_set.csv, removes them from unanswered.csv.
4. python nlp/scripts/train.py && python nlp/scripts/evaluate.py
"""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agribot.engine import INTENTS_JSON, NLP_DIR, UNANSWERED_CSV, ChatEngine  # noqa: E402

TO_LABEL = NLP_DIR / "data" / "to_label.csv"
TEST_SET = NLP_DIR / "data" / "test_set.csv"
FIELDS = ["text", "lang", "guess_1", "p_1", "guess_2", "p_2", "label", "split"]


def export():
    eng = ChatEngine(log_path=None)
    texts = list(dict.fromkeys(r["text"] for r in csv.DictReader(open(UNANSWERED_CSV, encoding="utf-8"))))
    with open(TO_LABEL, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        for t in texts:
            probs = eng.pipe.predict_proba([eng.lex.normalize(t)])[0]
            o = probs.argsort()[::-1]
            w.writerow({"text": t, "lang": eng.lex.detect_lang(t),
                        "guess_1": eng.pipe.classes_[o[0]], "p_1": round(probs[o[0]], 2),
                        "guess_2": eng.pipe.classes_[o[1]], "p_2": round(probs[o[1]], 2)})
    print(f"Wrote {len(texts)} questions to {TO_LABEL}. Fill 'label' and 'split', then run --merge.")


def merge():
    data = json.loads(INTENTS_JSON.read_text(encoding="utf-8"))
    by_tag = {i["tag"]: i for i in data["intents"]}
    rows = [r for r in csv.DictReader(open(TO_LABEL, encoding="utf-8")) if r["label"].strip()]
    done, n_train, n_test = set(), 0, 0
    with open(TEST_SET, "a", encoding="utf-8", newline="") as test_f:
        test_w = csv.writer(test_f)
        for r in rows:
            tag, split = r["label"].strip(), r["split"].strip().lower()
            if tag not in by_tag and tag not in ("none", "glossary"):
                print(f"SKIP unknown intent {tag!r} for {r['text']!r} (add the intent first)")
                continue
            if split == "test":
                test_w.writerow([r["text"], tag, r["lang"], "user_log"])
                n_test += 1
            elif tag in by_tag:
                by_tag[tag]["patterns"].append(r["text"])
                n_train += 1
            else:
                print(f"SKIP {r['text']!r}: '{tag}' rows can only go to the test split")
                continue
            done.add(r["text"])
    INTENTS_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(UNANSWERED_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header, keep = reader.fieldnames, [r for r in reader if r["text"] not in done]
    with open(UNANSWERED_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, header)
        w.writeheader()
        w.writerows(keep)
    print(f"Added {n_train} training patterns and {n_test} test items. Now retrain and evaluate.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", action="store_true")
    merge() if ap.parse_args().merge else export()
