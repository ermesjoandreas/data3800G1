"""
REST API for the GP visit models trained in notebooks/02_modelling.ipynb.

The models are read from models/manifest.json, which the notebook writes.
Run from the project folder (data3800G1/):

    uvicorn src.service.app:app --reload

Interactive docs: http://127.0.0.1:8000/docs
"""

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

MODEL_DIR = Path(__file__).resolve().parents[2] / "models"

# Filled at startup by load_models()
MANIFEST: dict = {}
MODELS: dict = {}  # model id -> saved bundle (pipeline, features, ...)


def load_models():
    manifest_path = MODEL_DIR / "manifest.json"
    if not manifest_path.exists():
        raise RuntimeError(
            f"{manifest_path} not found. Run notebooks/02_modelling.ipynb first to train and save the models.")
    MANIFEST.clear()
    MANIFEST.update(json.loads(manifest_path.read_text(encoding="utf-8")))
    MODELS.clear()
    for entry in MANIFEST["models"]:
        MODELS[entry["id"]] = joblib.load(MODEL_DIR / entry["file"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_models()
    yield


app = FastAPI(
    title="GP visit prediction API",
    description="Predicts whether a person has talked to their GP (fastlege) in the last 12 months, "
                "from age, gender, country and alcohol use (ESS). DATA3800 Group 1.",
    version="1.0",
    lifespan=lifespan,
)


class Person(BaseModel):
    """One survey respondent. The alcohol fields are optional: the 'base' models ignore them,
    and missing values are filled with the training median by the 'base + alcohol' models."""
    agea: int = Field(..., ge=15, le=110, description="Age in years")
    gndr: int = Field(..., ge=1, le=2, description="1 = male, 2 = female")
    cntry: str = Field(..., min_length=2, max_length=2, description="ISO country code, e.g. NO")
    alcfreq: Optional[int] = Field(None, ge=1, le=7, description="How often they drink, 1 = every day ... 7 = never")
    alcbnge: Optional[int] = Field(None, ge=1, le=5, description="How often they binge, 1 = daily ... 5 = never")
    alcwkdy: Optional[float] = Field(None, ge=0, description="Grams of alcohol on the last weekday")
    alcwknd: Optional[float] = Field(None, ge=0, description="Grams of alcohol on the last weekend day")

    model_config = {"json_schema_extra": {"examples": [
        {"agea": 45, "gndr": 2, "cntry": "NO", "alcfreq": 4, "alcbnge": 4, "alcwkdy": 0, "alcwknd": 24}
    ]}}


class Prediction(BaseModel):
    model_id: str
    model_name: str
    feature_set: str
    probability_gp_visit: float
    prediction: int
    label: str


def get_model(model_id: Optional[str]) -> tuple[str, dict]:
    model_id = model_id or MANIFEST["best"]
    if model_id not in MODELS:
        raise HTTPException(404, f"Unknown model '{model_id}'. See GET /models for valid ids.")
    return model_id, MODELS[model_id]


def predict_people(people: list[Person], model_id: Optional[str]) -> list[Prediction]:
    model_id, bundle = get_model(model_id)
    for p in people:
        if p.cntry.upper() not in MANIFEST["countries"]:
            raise HTTPException(422, f"Country '{p.cntry}' was not in the training data. "
                                     f"Valid: {', '.join(MANIFEST['countries'])}")
    rows = [{**p.model_dump(), "cntry": p.cntry.upper()} for p in people]
    X = pd.DataFrame(rows)[bundle["features"]]
    for col in X.columns.drop("cntry"):
        X[col] = pd.to_numeric(X[col])  # None -> NaN, filled by the pipeline's imputer
    proba = bundle["pipeline"].predict_proba(X)[:, 1]
    pred = bundle["pipeline"].predict(X)
    return [Prediction(model_id=model_id, model_name=bundle["model_name"], feature_set=bundle["feature_set"],
                       probability_gp_visit=round(float(pr), 4), prediction=int(y),
                       label="GP visit" if y == 1 else "no GP visit")
            for pr, y in zip(proba, pred)]


@app.get("/health")
def health():
    return {"status": "ok", "models_loaded": len(MODELS)}


@app.get("/models")
def list_models():
    """All saved models with their validation scores. 'best' is used when no model is given."""
    return {"best": MANIFEST["best"], "countries": MANIFEST["countries"], "models": MANIFEST["models"]}


@app.get("/models/{model_id}")
def model_info(model_id: str):
    for entry in MANIFEST["models"]:
        if entry["id"] == model_id:
            return entry
    raise HTTPException(404, f"Unknown model '{model_id}'. See GET /models for valid ids.")


@app.post("/predict", response_model=Prediction)
def predict(person: Person, model: Optional[str] = Query(None, description="Model id, default = best model")):
    """Predict for one person."""
    return predict_people([person], model)[0]


@app.post("/predict/batch", response_model=list[Prediction])
def predict_batch(people: list[Person], model: Optional[str] = Query(None, description="Model id, default = best model")):
    """Predict for several people at once."""
    if not people:
        return []
    return predict_people(people, model)


@app.post("/predict/compare", response_model=list[Prediction])
def predict_compare(person: Person):
    """Run the same person through every saved model."""
    return [predict_people([person], model_id)[0] for model_id in MODELS]
