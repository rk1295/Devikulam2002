import streamlit as st
import pandas as pd
import unicodedata

# -----------------------------------
# PAGE SETTINGS
# -----------------------------------
st.set_page_config(
    page_title="AC83 ദേവികുളം - വോട്ടർ തിരയൽ",
    layout="wide"
)

# Mobile-friendly UI
st.markdown("""
    <style>
        .block-container { padding-top: 1rem; padding-left: 0.6rem; padding-right: 0.6rem; }
        input[type="text"] { font-size: 1.1rem; }
        .stButton>button { width: 100%; padding: .6rem 1rem; font-size: 1rem; }
    </style>
""", unsafe_allow_html=True)

# -----------------------------------
# TEXT NORMALIZATION
# -----------------------------------
def normalize_text(x):
    """Normalize Malayalam text and strip whitespace."""
    try:
        return unicodedata.normalize("NFC", str(x)).strip()
    except:
        return ""

# -----------------------------------
# LOAD DATA
# -----------------------------------
@st.cache_data(show_spinner=True)
def load_data():
    try:
        df = pd.read_excel("AC83.xlsx", dtype=str)
    except Exception as e:
        st.error(f"Excel ഫയല്‍ തുറക്കാന്‍ കഴിഞ്ഞില്ല: {e}")
        return pd.DataFrame()

    # Columns we need to clean
    text_cols = [
        "FM_NM", "LAST_NM",
        "RLN_FM_NM", "RLN_LAST_NM",
        "HOUSE_NAME", "HOUSE_NO",
        "ID_CARD_NO"
    ]

    for col in text_cols:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").apply(normalize_text)

    # Full Voter Name (no NAN, no extra space)
    df["VOTER_NAME_FULL"] = (
        df["FM_NM"] + " " + df["LAST_NM"]
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    # Full Relation Name
    df["RELATION_NAME_FULL"] = (
        df["RLN_FM_NM"] + " " + df["RLN_LAST_NM"]
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    return df


df = load_data()
if df.empty:
    st.stop()

# -----------------------------------
# PAGE UI
# -----------------------------------
st.title("🗳️ ദേവികുളം (AC83) — വോട്ടർ തിരയൽ")
st.subheader("🔍 വോട്ടർ വിവരങ്ങൾ — മലയാളത്തിൽ നൽകുക")

st.markdown("### 📝 വിവരങ്ങൾ നൽകുക")

col1, col2 = st.columns(2)

with col1:
    voter_input = st.text_input(
        "വോട്ടറുടെ പേര് (Voter's Name)",
        placeholder="ഉദാ: രാജേഷ്"
    )

with col2:
    relation_input = st.text_input(
        "പിതാവ്/ഭര്‍ത്താവ് പേര് (Father's / Husband's Name)",
        placeholder="ഉദാ: ഗോപാലന്‍"
    )

# -----------------------------------
# SEARCH FUNCTION
# -----------------------------------
def safe_contains(series, value):
    """Case-insensitive Malayalam substring match."""
    if not value:
        return pd.Series([True] * len(series))
    return series.str.casefold().str.contains(value.casefold(), na=False)

# -----------------------------------
# SEARCH ACTION
# -----------------------------------
if st.button("🔍  തിരയുക (Search)"):

    name_part = normalize_text(voter_input)
    rname_part = normalize_text(relation_input)

    if not name_part and not rname_part:
        st.warning("⚠️ ദയവായി വോട്ടര്‍ പേര് അല്ലെങ്കില്‍ പിതാവ്/ഭര്‍ത്താവ് പേര് നൽകുക.")
        st.stop()

    results = df.copy()

    # Apply two main filters
    if name_part:
        results = results[safe_contains(results["VOTER_NAME_FULL"], name_part)]

    if rname_part:
        results = results[safe_contains(results["RELATION_NAME_FULL"], rname_part)]

    # -----------------------------------
    # SAFE SORTING (compatible with all pandas versions)
    # -----------------------------------
    sort_cols = [col for col in ["PART_CODE", "SL_NO_IN_PART"] if col in results.columns]
    if sort_cols:
        results = results.sort_values(sort_cols)

    # -----------------------------------
    # RESULTS
    # -----------------------------------
    if not results.empty:
        st.success(f"✔️ {len(results)} രേഖ(കൾ) കണ്ടെത്തി.")

        # Columns to show
        show_cols = [
            "ST_CODE", "AC_CODE", "PART_CODE", "SL_NO_IN_PART",
            "ID_CARD_NO",
            "VOTER_NAME_FULL", "AGE", "SEX",
            "RELATION_NAME_FULL", "RLN_TYPE",
            "HOUSE_NAME", "HOUSE_NO"
        ]

        show_cols = [c for c in show_cols if c in results.columns]

        st.dataframe(
            results[show_cols].reset_index(drop=True),
            use_container_width=True
        )

    else:
        st.error("❌ പൊരുത്തപ്പെടുന്ന വിവരങ്ങൾ കണ്ടെത്തിയില്ല.")
