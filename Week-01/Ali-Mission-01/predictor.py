import os
import re
import pandas as pd


def _infer_borough(wkt_str: str) -> str:
    try:
        nums = [float(x) for x in re.findall(r"-?\d+\.\d+", str(wkt_str))]
        if len(nums) >= 2:
            lon, lat = nums[0], nums[1]
            if lat < 40.65 and lon < -74.05:
                return "Staten Island"
            elif lat >= 40.798 and lon >= -73.935:
                return "Bronx"
            elif lon >= -73.96 and lat >= 40.68:
                return "Queens"
            elif lat < 40.705 and lon >= -74.045:
                return "Brooklyn"
            else:
                return "Manhattan"
    except Exception:
        pass
    return "Manhattan"


def _load_nyc_roads() -> pd.DataFrame:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "final_nyc_road_closures_predictions.csv")
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        if "borough" not in [c.lower() for c in df.columns] and "the_geom" in df.columns:
            df["borough"] = df["the_geom"].apply(_infer_borough)
        return df

    return pd.DataFrame(
        [
            {"street_name": "FDR Drive", "borough": "Manhattan", "status": "CLOSED", "reason": "Flood", "the_geom": "POINT (-73.9742 40.7359)"},
            {"street_name": "Belt Pkwy", "borough": "Brooklyn", "status": "CLOSED", "reason": "Flood", "the_geom": "POINT (-73.9496 40.5855)"},
            {"street_name": "Grand Central Pkwy", "borough": "Queens", "status": "CLOSED", "reason": "Snow/Ice", "the_geom": "POINT (-73.8448 40.7505)"},
            {"street_name": "Major Deegan Expy", "borough": "Bronx", "status": "CLOSED", "reason": "Snow/Ice", "the_geom": "POINT (-73.9249 40.8225)"},
            {"street_name": "Hylan Blvd", "borough": "Staten Island", "status": "CLOSED", "reason": "High Wind", "the_geom": "POINT (-74.0955 40.5681)"},
        ]
    )


def analyze_alert_and_predict_roads_smart(alert_text: str):
    text = alert_text.lower()

    # 1. حالات الإلغاء أو الطقس المستقر
    if any(word in text for word in ["cancel", "expired", "clear skies", "normal traffic"]):
        summary = {
            "status": "Alert Cancelled / Safe",
            "severity": "Low",
            "hazard_type": "None",
            "is_mock": False,
        }
        empty_df = pd.DataFrame(columns=["road_name", "street_name", "borough", "status", "reason", "risk_level", "the_geom"])
        return summary, empty_df

    # 2. تحديد نوع الخطر
    if any(w in text for w in ["snow", "blizzard", "ice", "winter", "freeze"]):
        hazard = "Snow/Ice"
    elif any(w in text for w in ["wind", "gust", "tree", "debris"]):
        hazard = "High Wind"
    else:
        hazard = "Flood"

    # 3. تحديد درجة الخطورة وعدد الشوارع الديناميكي
    if any(w in text for w in ["emergency", "life-threatening", "blizzard", "impassable", "submerged"]):
        severity = "High"
        road_status = "CLOSED"
        base_limit = 14
    elif any(w in text for w in ["warning", "closed", "heavy"]):
        severity = "High"
        road_status = "CLOSED"
        base_limit = 9
    else:
        severity = "Moderate"
        road_status = "OPEN"
        base_limit = 5

    # 4. استخراج المناطق المذكورة في النص
    borough_keywords = {
        "Manhattan": ["manhattan", "fdr", "west side"],
        "Brooklyn": ["brooklyn", "belt pkwy", "bqe"],
        "Queens": ["queens", "grand central"],
        "Bronx": ["bronx", "deegan"],
        "Staten Island": ["staten island", "hylan"],
    }
    mentioned_boroughs = [
        b for b, keys in borough_keywords.items() if any(k in text for k in keys)
    ]

    # 5. تصفية شوارع نيويورك الحقيقية وتنظيف أي قيم فارغة (NaN) تسبب خطأ 500
    roads_df = _load_nyc_roads().copy()

    if mentioned_boroughs and "borough" in roads_df.columns:
        filtered = roads_df[roads_df["borough"].isin(mentioned_boroughs)].copy()
        if filtered.empty:
            filtered = roads_df.copy()
    else:
        filtered = roads_df.copy()

    dynamic_count = min(len(filtered), base_limit + len(mentioned_boroughs) * 3)
    selected = filtered.head(dynamic_count).copy()

    # ضمان وجود كل أسماء الأعمدة المتوقعة في main.py و app.py
    street_col = next((c for c in selected.columns if "street" in c.lower() or "road" in c.lower() or "name" in c.lower()), None)
    if street_col:
        selected["road_name"] = selected[street_col].fillna("NYC Road Segment").astype(str)
        selected["street_name"] = selected["road_name"]
    else:
        selected["road_name"] = "NYC Road Segment"
        selected["street_name"] = "NYC Road Segment"

    selected["status"] = road_status
    selected["reason"] = hazard
    selected["risk_level"] = severity

    # استبدال أي NaN بنص فارغ لمنع خطأ 500 في FastAPI JSON serialization
    selected = selected.fillna("")

    summary = {
        "status": f"{severity} Risk - {hazard}",
        "severity": severity,
        "hazard_type": hazard,
        "affected_boroughs": mentioned_boroughs if mentioned_boroughs else ["NYC All"],
        "total_affected": len(selected),
        "is_mock": False,
    }

    return summary, selected
