import pandas as pd
import streamlit as st

def render_tabbed_media_tables(df: pd.DataFrame, clin_df: pd.DataFrame, start_dt, end_dt) -> None:
    """
    Renders separated tabbed tables for Clinical/HRI Alerts vs. All Filtered Articles,
    complete with dedicated CSV download buttons and clickable source links.
    """
    link_cfg = {
        "Article Link": st.column_config.LinkColumn("Source Link", display_text="Open Article ↗")
    }
    clean_all = df.drop(columns=["Year-Month"], errors="ignore")
    clean_clin = clin_df.drop(columns=["Year-Month"], errors="ignore")

    tab_clin, tab_all = st.tabs([
        f"🚨 Clinical & Symptom Alerts ({len(clean_clin):,})",
        f"📰 All Filtered Articles ({len(clean_all):,})"
    ])

    with tab_clin:
        st.download_button(
            f"📥 Download {len(clean_clin):,} Clinical Alerts (CSV)",
            clean_clin.to_csv(index=False).encode("utf-8"),
            f"TN_HEAT_Clinical_{start_dt}_to_{end_dt}.csv",
            "text/csv",
            type="primary"
        )
        if clean_clin.empty:
            st.info("No acute clinical heatstroke or symptom alerts in this date/district window.")
        else:
            st.dataframe(
                clean_clin,
                use_container_width=True,
                hide_index=True,
                column_config=link_cfg
            )

    with tab_all:
        st.download_button(
            f"📥 Download All {len(clean_all):,} Filtered Articles (CSV)",
            clean_all.to_csv(index=False).encode("utf-8"),
            f"TN_HEAT_All_Articles_{start_dt}_to_{end_dt}.csv",
            "text/csv"
        )
        st.dataframe(
            clean_all.head(1500),
            use_container_width=True,
            hide_index=True,
            column_config=link_cfg
        )
