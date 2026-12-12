#!/usr/bin/env python3
"""
FastAPI Backend for SoilScan: NPK scan, AgriBot chat, and the soil lexicon.
"""
import os
import sys
import tempfile
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from predict_api import SoilScanPredictor

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nlp"))
from agribot import ChatEngine, Lexicon  # noqa: E402

app = FastAPI(title="SoilScan NPK API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

predictor = None
chat_engine = None


@app.on_event("startup")
def load_models():
    global predictor, chat_engine
    chat_engine = ChatEngine()  # needs nlp/models/agribot.joblib (python nlp/scripts/train.py)
    model_file = Path("models_out/production_stack.joblib")
    if not model_file.exists():
        raise RuntimeError("Missing models_out/production_stack.joblib! Run export_models.py first.")
    predictor = SoilScanPredictor(model_path=model_file)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/scan")
async def analyze_soil(file: UploadFile = File(...)):
    suffix = Path(file.filename or "photo.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        res = predictor.predict_image(tmp_path)
        if res.get("status") == "error":
            raise HTTPException(status_code=422, detail=res)
        return res
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


class ChatRequest(BaseModel):
    message: str
    lang: str = "auto"                   # "en", "il" or "auto" (detect from the message)
    scan: dict | None = None             # scan result: {"N": "L", "P": "M", "K": "H"}, plus optional
                                         # soil_profile values (L, a, b, chroma, hue_deg) and "qc" flags


@app.post("/api/v1/chat")
def chat(req: ChatRequest):
    return chat_engine.reply(req.message, req.lang, req.scan)


@app.get("/api/v1/lexicon")
def lexicon(q: str = "", category: str = "", limit: int = 50):
    """Search the soil/agri lexicon by any form (English, Ilokano, Filipino, variants)."""
    q = q.strip().lower()
    rows = [r for r in chat_engine.lex.rows if r["category"] != "function"]
    if category:
        rows = [r for r in rows if r["category"] == category]
    if q:
        fields = ("en", "il", "fil", "kne", "ibl", "il_variants")
        rows = [r for r in rows if any(q in r[f].lower() for f in fields)]
    return rows[:limit]


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port)