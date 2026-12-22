# ---------------------------------------------------------
# Live Weather Alert Simulator (FastAPI Integration)
# ---------------------------------------------------------
with st.expander("Live Weather Alert Simulator (Test RoBERTa API)", expanded=False):
    st.markdown("Enter a National Weather Service (NWS) alert text to test live model inference:")
    
    sample_text = (
        "FLASH FLOOD WARNING IN EFFECT FOR MANHATTAN AND BROOKLYN. "
        "HEAVY RAINFALL CAUSING FLASH FLOODING ON FDR DRIVE AND BELT PARKWAY. "
        "ROADS ARE IMPASSABLE AND CLOSED TO TRAFFIC."
    )
    
    alert_input = st.text_area("Weather Alert Text", value=sample_text, height=90)
    api_url = st.text_input("FastAPI Endpoint URL", value="http://127.0.0")
    
    col_btn1, col_btn2 = st.columns([1, 4])
    with col_btn1:
        analyze_clicked = st.button("Analyze Weather Alert", type="primary", use_container_width=True)
    with col_btn2:
        if "live_df" in st.session_state:
            if st.button("Reset to Saved Dataset", use_container_width=False):
                del st.session_state["live_df"]
                st.rerun()

    if analyze_clicked:
        if not alert_input.strip():
            st.warning("Please enter a weather alert text first.")
        else:
            with st.spinner("Running RoBERTa NLP model & Geo-Matcher..."):
                try:
                    response = requests.post(
                        api_url,
                        json={"alert_text": alert_input},
                        timeout=15
                    )
                    if response.status_code == 200:
                        data = response.json()
                        # يدعم رجوع البيانات كقائمة مباشرة أو داخل مفتاح predictions/results
                        records = data if isinstance(data, list) else data.get("predictions", data.get("results", []))
                        
                        if records:
                            st.session_state["live_df"] = pd.DataFrame(records)
                            st.success(f"Live prediction complete! Found {len(records)} affected segments.")
                            st.rerun()
                        else:
                            st.info("Model analyzed the alert: No road closures predicted for this text.")
                    else:
                        st.error(f"API returned status code {response.status_code}: {response.text}")
                except requests.exceptions.ConnectionError:
                    st.error("Could not connect to FastAPI server. Make sure uvicorn is running on port 8000.")
                except Exception as e:
                    st.error(f"Error during live prediction: {e}")

# إذا كان هناك نتيجة حية محفوظة، استخدمها بدل الملف الثابت
if "live_df" in st.session_state:
    df = st.session_state["live_df"].copy()
    is_mock = False
    source_name = "Live FastAPI Inference"
