import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from app import common as C

sn = C.season()
C.setup("Model performance", "How well land features predict surface temperature in places the model has not seen, and what the model leans on.")
C.require_data()
R = C.load_json("model_results"); S = C.load_json("shap_results"); meta = R["_meta"]
C.note("The models estimate **relative surface temperature** from land cover, surroundings, terrain, population and OpenStreetMap features. They show associations. They do **not** show what would happen if the landscape changed, and they say nothing about other cities.")

st.subheader("How the models were tested")
st.markdown(f"Land was cut into {meta['block_km']:.0f} km squares in {meta['n_folds']} groups. Each model was trained without one group (plus a {meta['buffer_km']:.0f} km buffer around it) and scored on that group, so every cell is predicted by a model that never saw its surroundings. "
            "Ordinary random splits are shown only to illustrate how misleading they are, because neighbouring cells are very alike.")
FS = {"A_with_satellite_greenness": "A: with greenness from the same images", "B_without_satellite_greenness": "B: without satellite greenness (use for planning)", "C_B_without_distance_to_centre": "C: B without distance to the population centre"}
MN = {"linear_regression": "Linear Regression", "random_forest": "Random Forest", "gradient_boosting": "Gradient Boosting", "xgboost": "XGBoost", "mean_baseline": "Guess the average (baseline)"}
fs = st.radio("Feature set", list(FS), format_func=lambda k: FS[k], horizontal=True, index=1)
rows = []
for m in MN:
    r = R[f"{sn}|{fs}|{m}"]; p = r["pooled"]; h = r["hot_mean"]
    rows.append({"Model": MN[m], "R2": round(p["r2"], 2), "R2 range over folds": f"{r['r2_fold_min']:.2f} to {r['r2_fold_max']:.2f}", "MAE (C)": round(p["mae"], 2), "RMSE (C)": round(p["rmse"], 2),
                 "Hot precision": float("nan") if m == "mean_baseline" else round(h["precision"], 2), "Hot recall": float("nan") if m == "mean_baseline" else round(h["recall"], 2),
                 "Hot F1": float("nan") if m == "mean_baseline" else round(h["f1"], 2), "ROC-AUC": float("nan") if m == "mean_baseline" else round(h["roc_auc"], 2)})
tab = pd.DataFrame(rows)
st.subheader(f"{C.SEASON_LABEL[sn]}")
st.dataframe(tab, hide_index=True, width="stretch")
C.csv_button(tab, f"model_performance_{sn}.csv")
st.caption("R2: share of the spread explained (1 is perfect, 0 is no better than the average). MAE and RMSE: typical error in degrees C. 'Hot' means the hottest fifth of cells; precision is the share of flagged cells that are truly hot, recall the share of truly hot cells that were flagged.")

a, b = st.columns(2)
with a:
    st.subheader("Random splits overstate accuracy")
    rnd = [R[f"{k}|RANDOM_SPLIT_B|xgboost"]["pooled"]["r2"] for k in C.SEASONS]; spa = [R[f"{k}|B_without_satellite_greenness|xgboost"]["pooled"]["r2"] for k in C.SEASONS]
    fig = go.Figure([go.Bar(name="Random split", x=[C.SEASON_SHORT[k] for k in C.SEASONS], y=rnd, marker_color="#c9c3b6"), go.Bar(name="Spatial blocks", x=[C.SEASON_SHORT[k] for k in C.SEASONS], y=spa, marker_color=C.BLUE)])
    fig.update_layout(barmode="group", height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(title="R2 (XGBoost, set B)", range=[0, 1], gridcolor=C.LINE), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE, font=dict(color=C.INK), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, width="stretch")
with b:
    st.subheader("What the model leans on")
    sset = st.radio("Features", ["B_without_satellite_greenness", "A_with_satellite_greenness"], format_func=lambda k: "Without satellite greenness (B)" if k.startswith("B") else "With greenness (A)", horizontal=True, key="shapset")
    imp = S[f"{sn}|{sset}"]["mean_abs_shap"]; dr = S[f"{sn}|{sset}"]["direction_corr"]
    names = list(imp)[:10][::-1]
    fig = go.Figure(go.Bar(y=names, x=[imp[n] for n in names], orientation="h", marker_color=[C.ORANGE if dr[n] > 0 else C.BLUE for n in names],
                           hovertemplate="%{y}: %{x:.2f} C average push<extra></extra>"))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(title="mean absolute SHAP value (C)", gridcolor=C.LINE), plot_bgcolor=C.SURFACE, paper_bgcolor=C.SURFACE, font=dict(color=C.INK))
    st.plotly_chart(fig, width="stretch")
    st.caption("Orange: higher values of the feature go with warmer predictions. Blue: cooler. Explains the fitted model, not what would change if the landscape did.")

for f, cap in [("fig9_shap_and_prediction.png", "March to May: what the model leans on, and observed against predicted temperature on unseen blocks.")]:
    if (C.FIGS / f).exists():
        st.image(str(C.FIGS / f), caption=cap)
st.subheader("Reading the results honestly")
st.markdown("""
- The planning version (B) explains about half of the March to May pattern and less in the monsoon. Roughly half remains unexplained by these features.
- Greenness from the same satellite scene raises the score mostly because it restates the temperature, so it is not used for planning questions.
- Accuracy differs a lot between parts of the city (see the fold range).
- Elevation and distance to the centre can act as stand-ins for location, so part of the skill is geography, not mechanism.
- Model settings were fixed in advance and not tuned on the test areas.""")
