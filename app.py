"""Streamlit web interface for Competitor Ad & Pricing Scraper."""

import json
import os

import requests
import streamlit as st
from dotenv import load_dotenv

from scraper import (
    DEFAULT_URL,
    MODEL_NAME,
    OUTPUT_FILE,
    clean_visible_text,
    extract_competitor_info,
    fetch_webpage,
    load_results_history,
    save_results,
)

load_dotenv()

st.set_page_config(
    page_title="Competitor Ad & Pricing Scraper",
    page_icon="🔍",
    layout="wide",
)


def render_result_cards(result: dict) -> None:
    """Render extracted competitor details as structured cards and a features table."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        with st.container(border=True):
            st.caption("Competitor Name")
            st.markdown(f"**{result.get('competitor_name') or 'N/A'}**")
    with col2:
        with st.container(border=True):
            st.caption("Product / Plan")
            st.markdown(f"**{result.get('product_or_plan_name') or 'N/A'}**")
    with col3:
        with st.container(border=True):
            st.caption("Price")
            st.markdown(f"**{result.get('price') or 'N/A'}**")
    with col4:
        with st.container(border=True):
            st.caption("Billing Cycle")
            st.markdown(f"**{result.get('billing_cycle') or 'N/A'}**")

    with st.container(border=True):
        st.caption("Promotional Banner / Ad Copy")
        promo = result.get("promotional_banner_or_ad_copy")
        if promo:
            st.write(promo)
        else:
            st.caption("No promotional banner or ad copy detected.")

    features = result.get("key_features") or []
    st.markdown("#### Key Features")
    if features:
        feature_rows = [
            {"#": idx, "Key Feature": feature}
            for idx, feature in enumerate(features, start=1)
        ]
        st.dataframe(feature_rows, hide_index=True, use_container_width=True)
    else:
        st.caption("No key features extracted.")


def main() -> None:
    st.title("🔍 Competitor Ad & Pricing Scraper")
    st.caption(
        f"Scrape any public product or pricing page and extract structured insights using Gemini (`{MODEL_NAME}`)."
    )

    env_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    custom_api_key = ""
    with st.sidebar:
        st.header("Configuration")
        st.markdown(f"**Model:** `{MODEL_NAME}`")
        if env_api_key:
            st.success("API key loaded securely from .env (kept server-side).")
        else:
            st.warning("GEMINI_API_KEY is not set in .env.")
            custom_api_key = st.text_input(
                "Gemini API Key",
                value="",
                type="password",
                placeholder="Paste key for this session only",
                help="Stored only in memory for this session.",
            ).strip()

    active_api_key = env_api_key or custom_api_key

    with st.form("scrape_form"):
        url_col, btn_col = st.columns([5, 1.4], vertical_alignment="bottom")
        with url_col:
            target_url = st.text_input(
                "Competitor URL",
                value=DEFAULT_URL,
                placeholder="https://example.com/pricing",
            )
        with btn_col:
            submitted = st.form_submit_button(
                "Scrape & Analyze",
                type="primary",
                use_container_width=True,
            )

    if submitted:
        cleaned_url = target_url.strip()
        if not cleaned_url.startswith(("http://", "https://")):
            st.error("Please enter a valid URL starting with http:// or https://.")
        elif not active_api_key:
            st.error("GEMINI_API_KEY is missing. Add it to .env or the sidebar.")
        else:
            with st.spinner("Fetching webpage and analyzing with Gemini..."):
                try:
                    html = fetch_webpage(cleaned_url)
                    visible_text = clean_visible_text(html)
                    if not visible_text:
                        st.error("No visible text could be extracted from the page.")
                    else:
                        extracted = extract_competitor_info(
                            visible_text, cleaned_url, active_api_key
                        )
                        saved_entry = save_results(
                            extracted, OUTPUT_FILE, source_url=cleaned_url
                        )
                        st.session_state["latest_result"] = saved_entry
                        st.success("Analysis complete and saved to results.json!")
                except requests.RequestException as exc:
                    st.error(f"Failed to fetch webpage: {exc}")
                except Exception as exc:
                    st.error(f"Gemini extraction error: {exc}")

    latest_result = st.session_state.get("latest_result")
    if latest_result:
        st.divider()
        header_col, download_col = st.columns([4, 1.2], vertical_alignment="center")
        with header_col:
            st.subheader("Latest Extracted Result")
            if latest_result.get("source_url"):
                st.caption(f"Source: {latest_result['source_url']}")
        with download_col:
            st.download_button(
                label="Download JSON",
                data=json.dumps(latest_result, indent=2, ensure_ascii=False),
                file_name="competitor_result.json",
                mime="application/json",
                use_container_width=True,
            )

        render_result_cards(latest_result)

    st.divider()
    history = load_results_history(OUTPUT_FILE)
    hist_col, hist_dl_col = st.columns([4, 1.4], vertical_alignment="center")
    with hist_col:
        st.subheader("History (results.json)")
    with hist_dl_col:
        if history:
            st.download_button(
                label="Download All JSON",
                data=json.dumps(history, indent=2, ensure_ascii=False),
                file_name="results.json",
                mime="application/json",
                use_container_width=True,
            )

    if not history:
        st.info(
            "No saved results found in results.json yet. Enter a URL above and click 'Scrape & Analyze'."
        )
        return

    summary_rows = [
        {
            "Competitor Name": item.get("competitor_name", "N/A"),
            "Product / Plan": item.get("product_or_plan_name", "N/A"),
            "Price": item.get("price", "N/A"),
            "Billing Cycle": item.get("billing_cycle") or "N/A",
            "Promo Copy": item.get("promotional_banner_or_ad_copy") or "N/A",
            "Features": len(item.get("key_features") or []),
            "Source URL": item.get("source_url", "—"),
            "Scraped At": item.get("scraped_at", "—"),
        }
        for item in history
    ]
    st.dataframe(summary_rows, hide_index=True, use_container_width=True)

    for idx, item in enumerate(history, start=1):
        label = (
            f"#{idx} — {item.get('competitor_name', 'Unknown')} | "
            f"{item.get('product_or_plan_name', 'Plan')} ({item.get('price', 'N/A')})"
        )
        with st.expander(label, expanded=(idx == 1 and not latest_result)):
            if item.get("source_url"):
                st.caption(f"Source URL: {item['source_url']}")
            render_result_cards(item)


if __name__ == "__main__":
    main()
