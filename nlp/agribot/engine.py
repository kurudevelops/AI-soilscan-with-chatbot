"""AgriBot inference: intent classification + lexicon glossary + scan-aware replies."""
import bisect
import csv
import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path

import joblib

from .lexicon import Lexicon

NLP_DIR = Path(__file__).resolve().parent.parent
INTENTS_JSON = NLP_DIR / "data" / "intents.json"
MODEL_PATH = NLP_DIR / "models" / "agribot.joblib"
UNANSWERED_CSV = NLP_DIR / "data" / "unanswered.csv"
COLOR_REF_JSON = NLP_DIR / "data" / "soil_color_reference.json"

LEVEL_WORD = {"L": "Low", "M": "Medium", "H": "High"}
SCAN_INTENTS = {"my_scan_result", "fertilizer_guidance"}
GLOSSARY_DEFER = {"nutrient"}  # "what is NPK/nitrogen" -> richer explain_npk intent answers instead
GLOSSARY_Q = re.compile(
    r"^(?:what is|whats|what's|what are|what does|meaning of|define|ania ti|ania ngay ti|"
    r"ano ang|ano ba ang|ano yung|ano ung)\s+(?:the |a |an )?(.+?)(?:\s+mean|\s+meaning)?$"
)


class ChatEngine:
    def __init__(self, model_path=MODEL_PATH, intents_path=INTENTS_JSON, lexicon=None,
                 pipeline=None, conf_min=0.45, margin_min=0.15, use_normalization=True,
                 log_path=UNANSWERED_CSV):
        self.lex = lexicon or Lexicon()
        self.pipe = pipeline if pipeline is not None else joblib.load(model_path)
        data = json.loads(Path(intents_path).read_text(encoding="utf-8"))
        self.intents = {i["tag"]: i for i in data["intents"]}
        self.advice = data["nutrient_advice"]
        self.t = data["templates"]
        self.soil_text = data["soil_description"]
        self.color_ref = json.loads(COLOR_REF_JSON.read_text(encoding="utf-8"))
        self.conf_min, self.margin_min = conf_min, margin_min
        self.use_normalization = use_normalization
        self.log_path = log_path

    def _prep(self, text):
        return self.lex.normalize(text) if self.use_normalization else text.lower()

    def classify(self, text):
        """Return (tag or None, confidence, top-2 tags)."""
        probs = self.pipe.predict_proba([self._prep(text)])[0]
        order = probs.argsort()[::-1]
        p1, p2 = probs[order[0]], probs[order[1]]
        top2 = [self.pipe.classes_[i] for i in order[:2]]
        ok = p1 >= self.conf_min and (p1 - p2) >= self.margin_min
        return (top2[0] if ok else None), float(p1), top2

    def glossary(self, text, lang):
        m = GLOSSARY_Q.match(self.lex.normalize(text))
        row = m and self.lex.lookup(m.group(1))
        if not row or row["category"] in GLOSSARY_DEFER:
            return None
        names = {"il": "Ilokano", "fil": "Filipino", "kne": "Kankanaey", "ibl": "Ibaloi"}
        term = m.group(1)
        others = "; ".join(f"{names[k]}: {row[k]}" for k in names
                           if row[k] and row[k].lower() not in (row["en"].lower(), term))
        return self.t["glossary"][lang].format(
            term=term, en=row["en"], gloss="" if row["en"].lower() == term else f" — {row['en']}",
            others=f" ({others})" if others else "",
            definition=f" {row['definition_en']}" if row["definition_en"] else "",
        )

    def scan_reply(self, scan, lang):
        if not scan or not all(scan.get(k) in LEVEL_WORD for k in "NPK"):
            return self.t["no_scan"][lang]
        lines = [self.t["scan_header"][lang].format(**{k: LEVEL_WORD[scan[k]] for k in "NPK"})]
        lines += [f"- {self.advice[k][scan[k]][lang]}" for k in "NPK"]
        lines.append(self.t["scan_footer"][lang])
        return "\n".join(lines)

    def _rank(self, key, value):
        """Percentile rank (0-100) of a colour value within the SoilScan training photos."""
        return min(100, bisect.bisect_left(self.color_ref["percentiles"][key], value))

    def describe_soil(self, scan, lang):
        if not scan or not all(scan.get(k) in LEVEL_WORD for k in "NPK"):
            return self.t["no_scan"][lang]
        d = self.soil_text
        npk_line = self.t["scan_header"][lang].format(**{k: LEVEL_WORD[scan[k]] for k in "NPK"})
        try:
            L, chroma, hue = (float(scan[k]) for k in ("L", "chroma", "hue_deg"))
        except (KeyError, TypeError, ValueError):
            return f"{d['no_profile'][lang]}\n{npk_line}"

        r_L, r_c, r_h = self._rank("L", L), self._rank("chroma", chroma), self._rank("hue_deg", hue)
        tone = "dark" if r_L < 33 else "light" if r_L > 67 else "medium"
        hue_word = "reddish" if r_h < 33 else "yellowish" if r_h > 67 else None
        grey = r_c < 10
        name = " ".join([tone] + (["greyish"] if grey else []) + ([hue_word] if hue_word else []) + ["brown"])

        n = f"{self.color_ref['n_photos']:,}"
        lines = [d["name"][lang].format(name=name),
                 d[tone][lang].format(pct=100 - r_L if tone == "dark" else r_L, n=n)]
        if hue_word:
            lines.append(d[hue_word][lang])
        if grey:
            lines.append(d["greyish"][lang])
        lines.append(npk_line)
        if scan.get("qc"):
            lines.append(d["photo_note"][lang].format(qc=scan["qc"]))
        lines.append(d["caveat"][lang])
        return "\n".join(lines)

    def reply(self, text, lang="auto", scan=None):
        if lang not in ("en", "il"):
            lang = self.lex.detect_lang(text)
        if not self._prep(text).strip():
            return {"reply": self.t["fallback"][lang], "intent": None, "confidence": 0.0,
                    "lang": lang, "suggestions": []}

        tag, conf, top2 = self.classify(text)
        answer = self.glossary(text, lang)  # "what is <lexicon term>" beats the classifier
        if answer:
            tag = "glossary"
        elif tag == "describe_soil":
            answer = self.describe_soil(scan, lang)
        elif tag in SCAN_INTENTS and (scan or tag == "my_scan_result"):
            answer = self.scan_reply(scan, lang)
        elif tag:
            answer = random.choice(self.intents[tag][f"responses_{lang}"])

        if tag is None:
            self._log(text, top2[0], conf)
            return {"reply": self.t["fallback"][lang], "intent": None, "confidence": conf, "lang": lang,
                    "suggestions": [self.intents[t]["patterns"][0] for t in top2
                                    if t not in ("greeting", "goodbye")]}
        return {"reply": answer, "intent": tag, "confidence": conf, "lang": lang, "suggestions": []}

    def _log(self, text, guess, conf):
        if not self.log_path:
            return
        with open(self.log_path, "a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                    text.replace("\n", " "), guess, round(conf, 3)])
