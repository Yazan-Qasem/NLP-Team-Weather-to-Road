import pandas as pd

def analyze_alert_and_predict_roads_smart(alert_text: str):
    text = alert_text.lower()

    # محاكاة بسيطة: إذا النشرة فيها إلغاء
    if "cancel" in text or "expired" in text:
        summary = {
            "status": "Alert Cancelled / Low Risk",
            "severity": "Low",
            "is_mock": True,
        }
        roads_df = pd.DataFrame(columns=["road_name", "borough", "risk_level"])
        return summary, roads_df

    # محاكاة نشرة خطيرة (فيضان أو عاصفة)
    summary = {
        "status": "High Risk - Possible Closures",
        "severity": "High",
        "is_mock": True,
    }
    roads_df = pd.DataFrame([
        {"road_name": "Belt Pkwy", "borough": "Queens", "risk_level": "High"},
        {"road_name": "FDR Dr", "borough": "Manhattan", "risk_level": "Medium"},
        {"road_name": "I-278 (BQE)", "borough": "Brooklyn", "risk_level": "High"},
    ])
    return summary, roads_df
