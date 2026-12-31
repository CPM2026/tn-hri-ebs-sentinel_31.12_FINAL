import streamlit as st
import pandas as pd
import plotly.express as px

def render_tn_thermal_heatmap(weather_df, start_dt, end_dt):
    """
    Renders a 38-District x Date Open-Meteo Thermal Heatmap & Exceedance Summary
    for Tamil Nadu (State LGD: 33).
    """
    st.subheader("🔥 38-District Open-Meteo Thermal Surveillance Heatmap (LGD State: 33)")

    if weather_df is None or weather_df.empty:
        st.info("Open-Meteo weather data is unavailable for the selected date range.")
        return

    # Toggle between Ambient Max Temp and Apparent Heat Index
    c_opt, c_thresh = st.columns([1.2, 1])
    with c_opt:
        metric_choice = st.radio(
            "Select Thermal Metric",
            options=["Max_Temp_C", "Heat_Index_C"],
            format_func=lambda x: "Daily Max Temperature (°C)" if x == "Max_Temp_C" else "Apparent Temperature / Heat Index (°C)",
            horizontal=True
        )
    with c_thresh:
        alert_cutoff = st.slider(
            "Highlight Exceedance Threshold (°C)",
            min_value=35.0,
            max_value=46.0,
            value=40.0,
            step=0.5
        )

    # Format District Label with LGD Code (e.g., "568 - Chennai")
    df_plot = weather_df.copy()
    df_plot["District_LGD_Label"] = (
        df_plot["district_lgd"].astype(str) + " - " + df_plot["District_Name"].astype(str)
    )
    df_plot["Date_Str"] = pd.to_datetime(df_plot["Published_Date"]).dt.strftime("%Y-%m-%d")

    # Pivot into 38 Districts (rows) x Dates (columns)
    pivot_df = df_plot.pivot_table(
        index="District_LGD_Label",
        columns="Date_Str",
        values=metric_choice,
        aggfunc="max"
    )

    # Sort districts from hottest peak to coolest so high-risk districts appear at the top
    pivot_df = pivot_df.loc[pivot_df.max(axis=1).sort_values(ascending=False).index]

    # Render Interactive Plotly Heatmap
    fig_heat = px.imshow(
        pivot_df,
        labels=dict(x="Date (IST)", y="LGD Code - District", color="Temp (°C)"),
        color_continuous_scale=[
            [0.0, "#2b83ba"],   # Cool / Normal (<32°C)
            [0.35, "#abdda4"],  # Mild (35°C)
            [0.55, "#ffffbf"],  # Caution (37.5°C)
            [0.75, "#fdae61"],  # Heatwave Alert (>=40°C)
            [1.0, "#d7191c"]    # Extreme Heat (>=45°C)
        ],
        zmin=30,
        zmax=45,
        aspect="auto",
        height=820
    )
    fig_heat.update_layout(
        xaxis_nticks=20,
        margin=dict(l=10, r=10, t=30, b=10)
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    # District-Wise Thermal Exceedance Table (for NPCCHH / IHIP Reporting)
    st.markdown(f"#### 📊 District Thermal Exceedance Summary (Days ≥ {alert_cutoff}°C)")
    summary_df = (
        df_plot.groupby(["district_lgd", "District_Name"])
        .agg(
            Peak_Max_Temp_C=("Max_Temp_C", "max"),
            Mean_Max_Temp_C=("Max_Temp_C", "mean"),
            Peak_Heat_Index_C=("Heat_Index_C", "max"),
            Days_Above_Cutoff=(metric_choice, lambda s: int((s >= alert_cutoff).sum())),
            Days_Severe_45C=("Max_Temp_C", lambda s: int((s >= 45.0).sum()))
        )
        .reset_index()
        .sort_values(by=["Days_Above_Cutoff", "Peak_Max_Temp_C"], ascending=[False, False])
    )
    summary_df["Mean_Max_Temp_C"] = summary_df["Mean_Max_Temp_C"].round(1)

    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    csv_weather = summary_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Export 38-District Open-Meteo Thermal Summary (CSV)",
        data=csv_weather,
        file_name=f"TN_38Dist_OpenMeteo_Thermal_LGD33_{start_dt.strftime('%Y%m%d')}_to_{end_dt.strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
