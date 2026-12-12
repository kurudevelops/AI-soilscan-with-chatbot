"""Build nlp/data/soil_color_reference.json from the scan training features, so AgriBot can
describe a new soil relative to the SoilScan dataset ("darker than 80% of our samples").

    python nlp/scripts/build_color_reference.py [path/to/features_88.pkl]

Rerun whenever the scan dataset grows. Uses the same median CIELAB features as predict_api.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "research/All-Results/30-10-26/features_88.pkl"
df = pd.read_pickle(src)
F = np.vstack(df["f79"].values)

columns = {"L": F[:, 2], "chroma": F[:, 23], "hue_deg": np.degrees(F[:, 30])}
ref = {
    "source": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
    "n_photos": len(df),
    "n_patterns": int(df["pattern"].nunique()),
    "percentiles": {k: np.round(np.percentile(v, range(101)), 3).tolist() for k, v in columns.items()},
}
out = ROOT / "nlp/data/soil_color_reference.json"
out.write_text(json.dumps(ref), encoding="utf-8")
print(f"{ref['n_photos']} photos / {ref["n_patterns"]} NPK patterns -> {out}")
