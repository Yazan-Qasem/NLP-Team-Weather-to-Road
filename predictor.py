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


def _load_nyc_roads() -> list[dict]:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "final_nyc_road_closures_predictions.csv")
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path, dtype=str).fillna("")
        records = df.to_dict(orient="records")
        cleaned = []
        for r in records:
            geom = str(r.get("the_geom", ""))
            borough = str(r.get("borough", "")).strip()
            if not borough and geom:
                borough = _infer_borough(geom)
            street = (
                str(r.get("street_name") or r.get("road_name") or r.get("street") or "NYC Road Segment").strip()
            )
            cleaned.append(
                {
                    "road_name": street,
                    "street_name": street,
                    "borough": borough or "Manhattan",
                    "the_geom": geom,
                }
            )
        if cleaned:
            return cleaned

    return [
        {"road_name": "FDR Drive", "street_name": "FDR Drive", "borough": "Manhattan", "the_geom": "POINT (-73.9742 40.7359)"},
        {"road_name": "Belt Pkwy", "street_name": "Belt Pkwy", "borough": "Brooklyn", "the_geom": "POINT (-73.9496 40.5855)"},
        {"road_name": "Grand Central Pkwy", "street_name": "Grand Central Pkwy", "borough": "Queens", "the_geom": "POINT (-73.8448 40.7505)"},
        {"road_name": "Major Deegan Expy", "street_name": "Major Deegan Expy", "borough": "Bronx", "the_geom": "POINT (-73.9249 40.8225)"},
        {"road_name": "Hylan Blvd", "street_name": "Hylan Blvd", "borough": "Staten Island", "the_geom": "POINT (-74.0955 40.5681)"},
    ]


def analyze_alert_and_predict_roads_smart(alert_text: str):
    text = str(alert_text).lower()

    # 1. حالات الإلغاء أو الطقس المستقر
    if any(word in text for word in ["cancel", "expired", "clear skies", "normal traffic"]):
        summary = {
            "status": "Alert Cancelled / Safe",
            "severity": "Low",
            "hazard_type": "None",
            "is_mock": False,
        }
        return summary, []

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
        "Manhattan": ["manhattan", "new york", "fdr", "west side"],
        "Brooklyn": ["brooklyn", "kings", "belt pkwy", "bqe"],
        "Queens": ["queens", "grand central"],
        "Bronx": ["bronx", "deegan"],
        "Staten Island": ["staten island", "richmond", "hylan"],
    }
    mentioned_boroughs = [
        b for b, keys in borough_keywords.items() if any(k in text for k in keys)
    ]

    # 5. تصفية الشوارع وإرجاع قائمة قواميس بايثون نظيفة 100%
    all_roads = _load_nyc_roads()
    if mentioned_boroughs:
        filtered = [r for r in all_roads if r["borough"] in mentioned_boroughs]
        if not filtered:
            filtered = all_roads
    else:
        filtered = all_roads

    dynamic_count = min(len(filtered), base_limit + len(mentioned_boroughs) * 3)
    selected = []
    for r in filtered[:dynamic_count]:
        item = dict(r)
        item["status"] = road_status
        item["reason"] = hazard
        item["risk_level"] = severity
        selected.append(item)

    summary = {
        "status": f"{severity} Risk - {hazard}",
        "severity": severity,
        "hazard_type": hazard,
        "affected_boroughs": mentioned_boroughs if mentioned_boroughs else ["NYC All"],
        "total_affected": len(selected),
        "is_mock": False,
    }

    return summary, selected
