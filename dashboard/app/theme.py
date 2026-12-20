
import streamlit as st


def apply_hera_theme():
    """Apply consistent visual styling across HERA pages."""

    st.markdown(
        """
        <style>
        /* Main application background */
        .stApp {
            background-color: #0B0F14;
            color: #E8EDF3;
        }

        /* Main content width and spacing */
        .block-container {
            max-width: 1440px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background-color: #111821;
            border-right: 1px solid #263241;
        }

        /* Headings */
        h1, h2, h3 {
            color: #F3F6FA !important;
            letter-spacing: -0.025em;
        }

        /* Body text */
        p, label, .stCaption {
            color: #B5C0CD;
        }

        /* Metric cards */
        [data-testid="stMetric"] {
            background-color: #131C26;
            border: 1px solid #263545;
            padding: 18px;
            border-radius: 12px;
        }

        [data-testid="stMetricLabel"] {
            color: #A8B5C4;
        }

        [data-testid="stMetricValue"] {
            color: #F3F6FA;
        }

        /* Inputs */
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="textarea"] > div {
            background-color: #131C26;
            border-color: #344457;
        }

        /* Buttons */
        .stButton > button,
        .stDownloadButton > button {
            border-radius: 8px;
            border: 1px solid #344457;
            transition: all 0.2s ease;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            border-color: #42D6C5;
            color: #42D6C5;
        }

        /* Tables */
        [data-testid="stDataFrame"] {
            border: 1px solid #263545;
            border-radius: 10px;
            overflow: hidden;
        }

        /* Dividers */
        hr {
            border-color: #263241;
        }

        /* Alerts and information panels */
        [data-testid="stAlert"] {
            border-radius: 10px;
        }

        /* Links */
        a {
            color: #42D6C5 !important;
        }

        /* Avoid overly wide text blocks */
        [data-testid="stMarkdownContainer"] {
            line-height: 1.65;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
