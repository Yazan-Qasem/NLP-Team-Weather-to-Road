from typing import Any
import pandas as pd
import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from predictor import analyze_alert_and_predict_roads_smart

NWS_ALERTS_URL = "https://api.weather.gov/alerts/active"
NWS_HEADERS = {
    "User-Agent": "(WeatherToRoad-NLP-Project, student@example.edu)",
    "Accept": "application/geo+json",
}

app = FastAPI(title="Weather to Road API (Mock Mode)", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AlertRequest(BaseModel):
    alert_text: str = Field(..., min_length=3, description="نص النشرة الجوية")

def _dataframe_to_records(df: Any) -> list[dict[str, Any]]:
    if df is None or (isinstance(df, pd.DataFrame) and df.empty):
        return []
    if isinstance(df, pd.DataFrame):
        return df.where(pd.notnull(df), None).to_dict(orient="records")
    return list(df)

@app.get("/health")
def health_check():
    return {"status": "ok", "mode": "mock"}

@app.post("/predict-closures")
def predict_closures(payload: AlertRequest):
    summary, roads_df = analyze_alert_and_predict_roads_smart(payload.alert_text)
    roads_records = _dataframe_to_records(roads_df)
    return {
        "alert_text": payload.alert_text,
        "summary": summary,
        "predicted_roads_count": len(roads_records),
        "roads": roads_records,
    }

@app.get("/live-weather-alerts")
def live_weather_alerts(limit: int = Query(default=5, ge=1, le=20)):
    try:
        resp = requests.get(
            NWS_ALERTS_URL,
            params={"area": "NY"},
            headers=NWS_HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        features = resp.json().get("features", [])
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"تعذر جلب النشرات: {exc}") from exc

    nyc_keywords = ("new york", "queens", "brooklyn", "bronx", "manhattan", "staten island")
    results = []
    for feat in features:
        props = feat.get("properties", {})
        area_desc = (props.get("areaDesc") or "").lower()
        if not any(k in area_desc for k in nyc_keywords):
            continue

        headline = props.get("headline") or props.get("event") or ""
        description = props.get("description") or ""
        alert_text = f"{headline}. {description}".strip()
        summary, roads_df = analyze_alert_and_predict_roads_smart(alert_text)

        results.append({
            "event": props.get("event"),
            "area_desc": props.get("areaDesc"),
            "summary": summary,
            "roads": _dataframe_to_records(roads_df),
        })
        if len(results) >= limit:
            break

    return {"count": len(results), "alerts": results}
