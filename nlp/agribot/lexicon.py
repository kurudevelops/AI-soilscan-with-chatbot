"""Loads the soil/agri lexicon and provides the NLP helpers built on it:
normalization (spelling variants / inflections -> headword), language detection,
and glossary lookup."""
import csv
import re
import unicodedata
from pathlib import Path

LEXICON_CSV = Path(__file__).resolve().parent.parent / "lexicon" / "soil_lexicon.csv"

# Function words used only for language detection.
IL_MARKERS = {"ti", "iti", "ken", "nga", "ket", "kadi", "ngay", "dagiti", "kadagiti", "daytoy",
              "ania", "kasano", "apay", "no", "wenno", "adda", "awan", "saan", "mabalin", "siak",
              "sika", "ko", "mo", "man", "met", "laeng", "unay", "agyamanak", "naimbag"}
EN_MARKERS = {"what", "whats", "what's", "how", "why", "is", "are", "the", "my", "do", "does", "can", "i", "you", "it",
              "of", "to", "for", "and", "should", "this", "a", "an", "will", "if", "which", "me"}

_TOKEN = re.compile(r"[a-z0-9*]+(?:[-'][a-z0-9]+)*")


def _strip_accents(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def tokenize(text):
    return _TOKEN.findall(_strip_accents(text.lower()))


class Lexicon:
    def __init__(self, path=LEXICON_CSV):
        with open(path, encoding="utf-8") as f:
            self.rows = list(csv.DictReader(f))

        # variant/inflected form -> Ilokano headword (single tokens only)
        self.variant_map = {}
        for r in self.rows:
            head = r["il"].lower()
            for v in filter(None, r["il_variants"].lower().split("|")):
                if " " not in v and " " not in head:
                    self.variant_map[v] = head

        # glossary index: any surface form -> row (content words only)
        self.index = {}
        for r in self.rows:
            if r["category"] == "function":
                continue
            forms = [r["en"], r["il"], r["fil"], r["kne"], r["ibl"], *r["il_variants"].split("|")]
            for form in filter(None, forms):
                self.index.setdefault(" ".join(tokenize(form)), r)

        shared = {r["en"].lower() for r in self.rows if r["en"].lower() == r["il"].lower()}
        self.il_words = (IL_MARKERS | {r["il"].lower() for r in self.rows} | set(self.variant_map)) - shared
        self.en_words = (EN_MARKERS | {r["en"].lower() for r in self.rows}) - shared

    def normalize(self, text):
        """Lowercase, strip accents/punctuation, map Ilokano variants to their headword."""
        return " ".join(self.variant_map.get(t, t) for t in tokenize(text))

    def detect_lang(self, text):
        """Return 'il' or 'en' by counting lexicon/function-word hits. Ties -> 'en'."""
        toks = tokenize(text)
        il = sum(t in self.il_words for t in toks)
        en = sum(t in self.en_words for t in toks)
        return "il" if il > en else "en"

    def lookup(self, term):
        return self.index.get(" ".join(tokenize(term)))
