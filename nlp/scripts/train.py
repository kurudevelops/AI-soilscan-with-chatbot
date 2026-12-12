"""Train AgriBot and save nlp/models/agribot.joblib.

    python nlp/scripts/train.py            # with lexicon augmentation (default)
    python nlp/scripts/train.py --no-augment

Retrain whenever intents.json or soil_lexicon.csv changes.
"""
import argparse
import sys
from pathlib import Path

import joblib
from sklearn.model_selection import StratifiedKFold, cross_val_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agribot.engine import INTENTS_JSON, MODEL_PATH  # noqa: E402
from agribot.lexicon import Lexicon  # noqa: E402
from agribot.training import augment, build_pipeline, load_corpus  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--no-augment", action="store_true")
args = ap.parse_args()

lex = Lexicon()
samples = load_corpus(INTENTS_JSON)
print(f"{len(samples)} annotated patterns, {len({t for _, t in samples})} intents")

# Cross-validate on the original (non-augmented) patterns only.
X = [lex.normalize(t) for t, _ in samples]
y = [tag for _, tag in samples]
cv = cross_val_score(build_pipeline(), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=42),
                     scoring="f1_macro")
print(f"5-fold CV macro-F1 (no augmentation): {cv.mean():.3f} ± {cv.std():.3f}")

if not args.no_augment:
    samples = augment(samples, lex)
    print(f"{len(samples)} patterns after lexicon augmentation")

pipe = build_pipeline().fit([lex.normalize(t) for t, _ in samples], [tag for _, tag in samples])
MODEL_PATH.parent.mkdir(exist_ok=True)
joblib.dump(pipe, MODEL_PATH)
print(f"Saved {MODEL_PATH}")
