from datetime import datetime, timezone
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
import streamlit as st

# Page Config
st.set_page_config(
    page_title="RMG Costing Accuracy Survey & Admin Portal",
    page_icon="📋",
    layout="wide",
)

# Spreadsheet URL
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1UnDMS2Ko5XGS8Fu4CugtV1lKhCTNQ8BVKEA5HCGmPFQ/edit"


# Google Sheets Connection using gspread & st.secrets["connections"]["gsheets"]
def get_gsheet_client():
    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    gs_secrets = st.secrets["connections"]["gsheets"]
    raw_key = gs_secrets["private_key"]
    formatted_key = raw_key.replace("\\n", "\n") if "\\n" in raw_key else raw_key

    creds_dict = {
        "type": gs_secrets["type"],
        "project_id": gs_secrets["project_id"],
        "private_key_id": gs_secrets["private_key_id"],
        "private_key": formatted_key,
        "client_email": gs_secrets["client_email"],
        "client_id": gs_secrets["client_id"],
        "auth_uri": gs_secrets["auth_uri"],
        "token_uri": gs_secrets["token_uri"],
        "auth_provider_x509_cert_url": gs_secrets["auth_provider_x509_cert_url"],
        "client_x509_cert_url": gs_secrets["client_x509_cert_url"],
        "universe_domain": gs_secrets.get("universe_domain", "googleapis.com"),
    }

    creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    return gspread.authorize(creds)


def load_data_from_sheet() -> pd.DataFrame:
    try:
        client = get_gsheet_client()
        sheet = client.open_by_url(SPREADSHEET_URL).sheet1
        data = sheet.get_all_records()
        return pd.DataFrame(data)
    except Exception as e:
        st.error(f"Error loading data from Google Sheets: {e}")
        return pd.DataFrame()


def save_data_to_sheet(new_row_df: pd.DataFrame) -> bool:
    try:
        client = get_gsheet_client()
        sheet = client.open_by_url(SPREADSHEET_URL).sheet1

        headers = list(new_row_df.columns)
        existing = sheet.get_all_values()
        if not existing:
            sheet.append_row(headers, value_input_option="USER_ENTERED")
        elif existing[0] != headers:
            sheet.update("A1", [headers])

        raw_values = [
            val.item() if hasattr(val, "item") else val for val in new_row_df.iloc[0]
        ]
        row_values = ["" if pd.isna(v) else v for v in raw_values]

        sheet.append_row(row_values, value_input_option="USER_ENTERED")
        return True
    except Exception as e:
        st.error(f"Error saving to Google Sheets: {e}")
        return False


# Session State Initialization
if "custom_questions" not in st.session_state:
    st.session_state.custom_questions = []

if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

LIKERT_LABELS = {
    1: "1 - Strongly Disagree",
    2: "2 - Disagree",
    3: "3 - Neutral",
    4: "4 - Agree",
    5: "5 - Strongly Agree",
}

IMPACT_LABELS = {
    1: "1 - Very Low Impact / Rarely",
    2: "2 - Low Impact",
    3: "3 - Moderate Impact",
    4: "4 - High Impact",
    5: "5 - Severe / Critical Impact",
}

st.title("Impact of Costing Accuracy in RMG Industry Survey")
st.markdown(
    "Academic Research Survey on Merchandising Performance, Profitability, Buyer Satisfaction, "
    "and Order Execution Efficiency in Bangladesh."
)
st.divider()

# ==========================================
# SIDEBAR: ADMIN LOGIN, CODING LEGEND & PANEL
# ==========================================
st.sidebar.header("Admin Portal Access")

admin_password_input = st.sidebar.text_input(
    "Enter Admin Password:", type="password", placeholder="Enter password..."
)
ADMIN_SECRET_KEY = "buftAmm"

if admin_password_input == ADMIN_SECRET_KEY:
    st.session_state.is_admin = True
    st.sidebar.success("Admin Access Granted!")
else:
    if admin_password_input:
        st.sidebar.error("Incorrect Password!")
    st.session_state.is_admin = False

# Scale & Coding Legend in Sidebar
st.sidebar.divider()
st.sidebar.header("Scale & Coding Legend")
st.sidebar.markdown(
    """
- **Likert Multiple Choice (1-5):**
  - `1` = Strongly Disagree
  - `2` = Disagree
  - `3` = Neutral
  - `4` = Agree
  - `5` = Strongly Agree
- **Impact Grading Choice (1-5):**
  - `1` = Very Low Impact / Rarely
  - `2` = Low Impact
  - `3` = Moderate Impact
  - `4` = High Impact
  - `5` = Severe / Critical Impact
- **Checkbox:**
  - Checked = `1` (Yes / Active)
  - Unchecked = `0` (No / Inactive)
"""
)

# IF ADMIN IS LOGGED IN, SHOW ADMIN CONTROLS
if st.session_state.is_admin:
    st.sidebar.divider()
    st.sidebar.header("Dynamic Question System")

    with st.sidebar.form("add_question_form", clear_on_submit=True):
        new_q_code = st.text_input("Question Code (e.g., CA6, MP6):", placeholder="CA6")
        new_q_text = st.text_area(
            "Question Statement (English):", placeholder="Enter statement..."
        )
        new_q_section = st.selectbox(
            "Select Section:",
            [
                "Part 1: Pre-Order Costing Accuracy (CA)",
                "Part 2: Merchandising Performance (MP)",
                "Part 3: Factory Profitability & Cost Leakage (FP)",
                "Part 4: Order Execution & Buyer Satisfaction (OE & BS)",
                "Part 5: Costing Tools & Strategies (Checkboxes)",
            ],
        )
        new_q_type = st.selectbox(
            "Select Question Type:",
            ["Multiple Choice (1-5)", "Grading Scale (1-5)", "Checkbox"],
        )
        add_btn = st.form_submit_button("Add Question")

        if add_btn:
            if new_q_code and new_q_text:
                st.session_state.custom_questions.append(
                    {
                        "code": new_q_code.strip(),
                        "text": new_q_text.strip(),
                        "section": new_q_section,
                        "type": new_q_type,
                    }
                )
                st.sidebar.success(f"Question '{new_q_code}' added successfully!")
            else:
                st.sidebar.error("Please fill in both Code and Statement.")

    if st.session_state.custom_questions:
        st.sidebar.markdown("---")
        st.sidebar.subheader("Added Custom Questions:")
        for q in st.session_state.custom_questions:
            st.sidebar.caption(f"**[{q['code']}]** {q['text']} *({q['type']})*")
else:
    st.sidebar.info("Admin features are locked. Enter the correct password above to unlock.")

# ==========================================
# SIDEBAR FOOTER: DEVELOPER CREDIT
# ==========================================
st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    <div style='text-align: center; color: gray; font-size: 13px;'>
        Developed by <b>Md. Mehedi Khan</b>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# SECTION A: SCREENING & DEMOGRAPHIC PROFILE
# ==========================================
st.header("SECTION A: Screening, Demographic & Factory Profile")

consent = st.radio(
    "A1. Informed Consent: Participation is voluntary and responses are kept strictly confidential for academic research. Do you agree to participate?",
    options=["Yes, I agree to participate", "No"],
    horizontal=True,
)

if consent == "No":
    st.warning("Thank you for your time. You have chosen not to participate.")
    st.stop()

col1, col2 = st.columns(2)

with col1:
    factory_type = st.selectbox(
        "A2. Primary Product Category / Factory Type:",
        [
            "Knitwear",
            "Woven Tops & Bottoms",
            "Denim",
            "Sweater / Flat-Knit",
            "Outerwear / Multi-Product",
            "Buying House",
        ],
    )
    position = st.selectbox(
        "A3. Your Current Functional Role / Position:",
        [
            "Merchandiser / Assistant Merchandiser",
            "Senior Merchandiser / Merchandising Manager",
            "Head of Merchandising / Director / GM",
            "Industrial Engineering (IE) / Work Study / PPC",
            "Costing, Finance & Commercial Analyst",
        ],
    )
    experience = st.selectbox(
        "A4. Total Years of Experience in Bangladesh RMG:",
        ["Less than 2 years", "2 – 5 years", "6 – 10 years", "More than 10 years"],
    )
    hub_location = st.selectbox(
        "A5. Primary Industrial Zone / Location:",
        [
            "Dhaka (Mirpur, Uttara, Tejgaon, Banani, Gulshan)",
            "Gazipur / Tongi",
            "Savar / Ashulia / DEPZ",
            "Narayanganj / BSCIC",
            "Chattogram / CEPZ",
            "Other",
        ],
    )

with col2:
    factory_scale = st.selectbox(
        "A6. Factory Scale (Active Sewing Lines):",
        [
            "Small (< 10 lines)",
            "Medium (10 – 25 lines)",
            "Large (26 – 50 lines)",
            "Very Large / Vertical Composite (> 50 lines)",
            "N/A (Buying House)",
        ],
    )
    turnover = st.selectbox(
        "A7. Annual Export Turnover (USD):",
        ["Less than $5 Million", "$5M – $15M", "$15M – $30M", "Above $30M"],
    )
    audit_freq = st.selectbox(
        "A8. Frequency of Post-Order Cost Variance Audits (Pre-Cost vs. Actual Cost):",
        [
            "Never",
            "Rarely (only when major losses occur)",
            "Occasionally (selected styles/buyers)",
            "Regularly (for all completed orders)",
        ],
    )
    avg_variance = st.selectbox(
        "A9. Average Variance Between Pre-Order Costing & Actual Post-Production Cost:",
        ["Less than 1%", "1% – 3%", "3.1% – 5%", "More than 5%", "Not tracked / Unknown"],
    )

st.divider()

# ==========================================
# SECTION B: CORE RESEARCH VARIABLES (MULTIPLE CHOICE)
# ==========================================
st.header("SECTION B: Core Research Variables")

survey_responses = {}
checkbox_responses = {}

# PART 1: PRE-ORDER COSTING ACCURACY (CA1 - CA5)
st.subheader("Part 1: Pre-Order Costing Accuracy & Technical Precision")
part1_questions = [
    (
        "CA1",
        "Fabric consumption (GSM, CAD marker efficiency, and shrinkage/wastage allowances) is calculated accurately before quoting FOB prices.",
    ),
    (
        "CA2",
        "Standard Allocated  Minutes (SAM) and realistic style-specific line efficiency rates are verified with Industrial Engineering (IE) during pre-costing.",
    ),
    (
        "CA3",
        "Trims, accessories, packaging, and Minimum Order Quantity (MOQ) surcharges are fully captured in initial cost sheets.",
    ),
    (
        "CA4",
        "Factory overheads (utilities, compliance, commercial charges, and bank/LC financing costs) are systematically allocated rather than guessed.",
    ),
    (
        "CA5",
        "Raw material price volatility (yarn, dyes, accessories) and buffer margins are accurately integrated into initial quotations.",
    ),
     (
        "CA6",
        "Minimum Order Quantity (MOQ) surcharges are fully captured in initial cost sheets.",
    ),
]

for code, text in part1_questions:
    survey_responses[code] = st.radio(
        f"[{code}] {text}",
        options=[1, 2, 3, 4, 5],
        index=2,
        format_func=lambda x: LIKERT_LABELS[x],
        horizontal=True,
        key=code,
    )
st.divider()

# PART 2: APPAREL MERCHANDISING PERFORMANCE (MP1 - MP5)
st.subheader("Part 2: Apparel Merchandising Performance")
part2_questions = [
    (
        "MP1",
        "Accurate pre-costing enables merchandisers to submit competitive FOB quotes within tight buyer turnaround deadlines.",
    ),
    (
        "MP2",
        "Data-backed cost breakdowns strengthen merchandisers' positions during open-book costing negotiations with buyers.",
    ),
    (
        "MP3",
        "Our factory rarely loses profitable buyer tenders due to arbitrary 'safety buffers' inflating quoted prices.",
    ),
    (
        "MP4",
        "Standardized costing templates improve coordination between merchandising, IE, sourcing, and finance teams.",
    ),
    (
        "MP5",
        "Accurate pre-costing reduces time wasted on repeated cost revisions and unapproved quote resubmissions.",
    ),
]

for code, text in part2_questions:
    survey_responses[code] = st.radio(
        f"[{code}] {text}",
        options=[1, 2, 3, 4, 5],
        index=2,
        format_func=lambda x: LIKERT_LABELS[x],
        horizontal=True,
        key=code,
    )
st.divider()

# PART 3: FACTORY PROFITABILITY & COST LEAKAGE IMPACT (FP1 - FP4 & IMP1 - IMP4)
st.subheader("Part 3A: Factory Profitability & Margin Protection")
part3a_questions = [
    (
        "FP1",
        "Accurate pre-order costing consistently protects our targeted net profit margin per order.",
    ),
    (
        "FP2",
        "Precise BOM and wastage allowances minimize unbudgeted fabric and trim re-procurement costs.",
    ),
    (
        "FP3",
        "Realistic CM and SAM estimates reduce unbudgeted off-day overtime and emergency air-freight penalties.",
    ),
    (
        "FP4",
        "Accurate overhead allocation prevents complex or small-batch styles from generating hidden financial losses.",
    ),
]

for code, text in part3a_questions:
    survey_responses[code] = st.radio(
        f"[{code}] {text}",
        options=[1, 2, 3, 4, 5],
        index=2,
        format_func=lambda x: LIKERT_LABELS[x],
        horizontal=True,
        key=code,
    )

st.subheader("Part 3B: Severity of Costing Error Impacts")
grading_questions = [
    (
        "IMP1",
        "Severity of unexpected net profit/margin erosion caused by pre-costing underestimation:",
    ),
    (
        "IMP2",
        "Severity of delayed raw material procurement and lead-time overruns due to BOM/consumption errors:",
    ),
    (
        "IMP3",
        "Severity of buyer relationship strain and price dispute claims resulting from costing revisions:",
    ),
    (
        "IMP4",
        "Frequency/severity of emergency air-shipment penalties incurred due to poor initial time/cost budgeting:",
    ),
]

for code, text in grading_questions:
    survey_responses[code] = st.radio(
        f"[{code}] {text}",
        options=[1, 2, 3, 4, 5],
        index=2,
        format_func=lambda x: IMPACT_LABELS[x],
        horizontal=True,
        key=code,
    )
st.divider()

# PART 4: ORDER EXECUTION EFFICIENCY & BUYER SATISFACTION (OE1 - OE4 & BS1 - BS4)
st.subheader("Part 4: Order Execution Efficiency & Buyer Satisfaction")
part4_questions = [
    (
        "OE1",
        "Accurate pre-costing BOM data ensures raw materials arrive on time without causing sewing line stoppages.",
    ),
    (
        "OE2",
        "Realistic SAM and learning-curve assumptions prevent severe production bottlenecks and Work-In-Process (WIP) pileups.",
    ),
    (
        "OE3",
        "Proper budget allocation for pre-production testing and quality control reduces rework and AQL inspection failures.",
    ),
    (
        "OE4",
        "Accurate capacity-aligned costing enables the factory to achieve On-Time, In-Full (OTIF) delivery targets consistently.",
    ),
    (
        "BS1",
        "Accurate initial costing prevents us from requesting mid-order price increases or trim downgrades from buyers.",
    ),
    (
        "BS2",
        "Transparent and accurate open-costing builds long-term strategic trust with international buyers.",
    ),
    (
        "BS3",
        "Consistent costing accuracy directly leads to higher repeat seasonal order rates from existing buyers.",
    ),
    (
        "BS4",
        "Reliable costing discipline helps our factory achieve preferred ('A-tier') strategic vendor status.",
    ),
]

for code, text in part4_questions:
    survey_responses[code] = st.radio(
        f"[{code}] {text}",
        options=[1, 2, 3, 4, 5],
        index=2,
        format_func=lambda x: LIKERT_LABELS[x],
        horizontal=True,
        key=code,
    )
st.divider()

# PART 5: CHECKBOX QUESTIONS (Costing Tools & Strategies)
st.subheader("Part 5: Costing Tools & Strategies Utilized")
st.write("Select all tools, software, or strategies your factory regularly utilizes:")

tool_options = {
    "TOOL_EXCEL": "Advanced Excel-based Costing Models & Macros",
    "TOOL_ERP": "Enterprise Resource Planning (ERP) Software (e.g., SAP, BlueCherry, FastReact, WFX)",
    "TOOL_CAD": "Automated CAD Marker & Fabric Consumption Calculators",
    "TOOL_ABC": "Activity-Based Costing (ABC) for Overhead & Complex Style Allocation",
    "TOOL_HISTORICAL": "Historical Database of Past Orders & Post-Mortem Variance Benchmarks",
    "TOOL_BUFFER": "Standardized Buffer Pricing for Raw Material & Utility Fluctuations",
}

for key, label in tool_options.items():
    checkbox_responses[key] = st.checkbox(label, key=key)
st.divider()

# Dynamic Custom Questions Injection
if st.session_state.custom_questions:
    st.subheader("Additional / Custom Questions")
    for idx, custom_q in enumerate(st.session_state.custom_questions):
        code = custom_q["code"]
        text = custom_q["text"]
        q_type = custom_q.get("type", "Multiple Choice (1-5)")
        widget_key = f"custom_{code}_{idx}"

        if q_type in ("Multiple Choice (1-5)", "Slider (1-5)", "Slider (0-5)"):
            survey_responses[code] = st.radio(
                f"[{code}] {text}",
                options=[1, 2, 3, 4, 5],
                index=2,
                format_func=lambda x: LIKERT_LABELS[x],
                horizontal=True,
                key=widget_key,
            )
        elif q_type == "Grading Scale (1-5)":
            survey_responses[code] = st.radio(
                f"[{code}] {text}",
                options=[1, 2, 3, 4, 5],
                index=2,
                format_func=lambda x: IMPACT_LABELS[x],
                horizontal=True,
                key=widget_key,
            )
        elif q_type == "Checkbox":
            checkbox_responses[code] = st.checkbox(
                f"[{code}] {text}",
                key=widget_key,
            )
    st.divider()

# ==========================================
# SECTION C: QUALITATIVE FEEDBACK & SUBMIT
# ==========================================
st.header("SECTION C: Open-Ended / Qualitative Feedback")
q_challenges = st.text_area(
    "C1. What are the major challenges you face while preparing pre-costing sheets for complex garment styles?"
)
q_erp = st.text_area(
    "C2. How does your factory leverage digital tools (ERP, CAD, IE databases) or post-order audits to improve overall cost efficiency?"
)

submit_button = st.button("Submit Survey Response", type="primary")

# ==========================================
# DATA SAVING TO GOOGLE SHEETS
# ==========================================
if submit_button:
    response_data = {
        "Timestamp_UTC": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "Consent": consent,
        "Factory Type": factory_type,
        "Position": position,
        "Experience": experience,
        "Hub Location": hub_location,
        "Factory Scale": factory_scale,
        "Turnover": turnover,
        "Post-Order Audit": audit_freq,
        "Avg Cost Variance": avg_variance,
        **survey_responses,
        **{k: (1 if v else 0) for k, v in checkbox_responses.items()},
        "Challenges": q_challenges,
        "ERP Usage": q_erp,
    }

    new_df = pd.DataFrame([response_data])
    with st.spinner("Saving survey response to Google Sheets..."):
        if save_data_to_sheet(new_df):
            st.balloons()
            st.success("ধন্যবাদ! আপনার সার্ভে রেসপন্স সফলভাবে গুগল শিটসে সংরক্ষিত হয়েছে।")

# ==========================================
# ADMIN DASHBOARD & DATA EXPORT
# ==========================================
if st.session_state.is_admin:
    st.divider()
    st.header("Admin Dashboard & Data Export")

    df_saved = load_data_from_sheet()
    if not df_saved.empty:
        st.metric(label="Total Survey Responses Collected", value=len(df_saved))

        st.subheader("Live Response Data Preview (Google Sheets):")
        st.dataframe(df_saved, use_container_width=True)

        csv_data = df_saved.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Survey Responses as CSV",
            data=csv_data,
            file_name="rmg_costing_survey_responses.csv",
            mime="text/csv",
            type="primary",
        )
    else:
        st.warning("No survey responses recorded yet or unable to connect to Google Sheet.")
