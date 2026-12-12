"""Corpus loading, lexicon-based augmentation, and the classifier pipeline."""
import json
import random

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer

from .lexicon import tokenize


def load_corpus(intents_path):
    data = json.loads(open(intents_path, encoding="utf-8").read())
    return [(p, i["tag"]) for i in data["intents"] for p in i["patterns"]]


def build_pipeline():
    # Character n-grams tolerate Ilokano affixes and spelling variation (agmula/inmula,
    # kasano/kasanu) that exact word matching misses; word n-grams keep phrase cues.
    features = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True)),
    ])
    return make_pipeline(features, LogisticRegression(C=20, max_iter=5000, class_weight="balanced"))


def augment(samples, lexicon, per_pattern=3, seed=42):
    """Code-switching augmentation: swap a lexicon term for its equivalent in another
    language (e.g. "best fertilizer" -> "best abono" / "best pataba"), mimicking how
    CAR farmers mix English, Ilokano and Filipino."""
    rng = random.Random(seed)
    swaps = {}
    for r in lexicon.rows:
        if r["category"] == "function":
            continue
        forms = {f.lower() for f in (r["en"], r["il"], r["fil"]) if f and " " not in f}
        for f in forms:
            swaps.setdefault(f, set()).update(forms - {f})

    out = []
    for text, tag in samples:
        toks = tokenize(text)
        options = [(i, alt) for i, t in enumerate(toks) for alt in sorted(swaps.get(t, ()))]
        for i, alt in rng.sample(options, min(per_pattern, len(options))):
            out.append((" ".join(toks[:i] + [alt] + toks[i + 1:]), tag))
    return samples + out
