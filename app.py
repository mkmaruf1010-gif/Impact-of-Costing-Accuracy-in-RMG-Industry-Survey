from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Bangladesh RMG Costing Accuracy Survey",
    page_icon="🧵",
    layout="centered",
)

LIKERT_OPTIONS = {
    1: "1 — Strongly Disagree",
    2: "2 — Disagree",
    3: "3 — Neutral",
    4: "4 — Agree",
    5: "5 — Strongly Agree",
}

CA_ITEMS = [
    (
        "Q11_CA1",
        "Q11 (CA1): Fabric consumption (GSM, CAD marker efficiency, and shrinkage/wastage allowances) is calculated accurately before quoting FOB prices.",
    ),
    (
        "Q12_CA2",
        "Q12 (CA2): Standard Allowed Minutes (SAM) and realistic style-specific line efficiency rates are verified with Industrial Engineering (IE) during pre-costing.",
    ),
    (
        "Q13_CA3",
        "Q13 (CA3): Trims, accessories, packaging, and Minimum Order Quantity (MOQ) surcharges are fully captured in initial cost sheets.",
    ),
    (
        "Q14_CA4",
        "Q14 (CA4): Factory overheads (utilities, compliance, commercial charges, and financing costs) are systematically allocated rather than guessed.",
    ),
    (
        "Q15_CA5",
        "Q15 (CA5): Final actual production costs closely match initial pre-order cost estimates.",
    ),
]

MP_ITEMS = [
    (
        "Q16_MP1",
        "Q16 (MP1): Accurate pre-costing enables merchandisers to submit competitive FOB quotes within tight buyer turnaround deadlines.",
    ),
    (
        "Q17_MP2",
        "Q17 (MP2): Data-backed cost breakdowns strengthen merchandisers' positions during open-book costing negotiations with buyers.",
    ),
    (
        "Q18_MP3",
        "Q18 (MP3): Our factory rarely loses profitable buyer tenders due to arbitrary 'safety buffers' inflating quoted prices.",
    ),
    (
        "Q19_MP4",
        "Q19 (MP4): Standardized costing templates improve coordination between merchandising, IE, sourcing, and finance teams.",
    ),
    (
        "Q20_MP5",
        "Q20 (MP5): Accurate pre-costing reduces time wasted on repeated cost revisions and unapproved quote resubmissions.",
    ),
]

FP_ITEMS = [
    (
        "Q21_FP1",
        "Q21 (FP1): Accurate pre-order costing consistently protects our targeted net profit margin per order.",
    ),
    (
        "Q22_FP2",
        "Q22 (FP2): Precise BOM and wastage allowances minimize unbudgeted fabric and trim re-procurement costs.",
    ),
    (
        "Q23_FP3",
        "Q23 (FP3): Realistic CM and SAM estimates reduce unbudgeted off-day overtime and emergency air-freight penalties.",
    ),
    (
        "Q24_FP4",
        "Q24 (FP4): Accurate overhead allocation prevents complex or small-batch styles from generating hidden financial losses.",
    ),
]

OE_ITEMS = [
    (
        "Q25_OE1",
        "Q25 (OE1): Accurate pre-costing BOM data ensures raw materials arrive on time without causing sewing line stoppages.",
    ),
    (
        "Q26_OE2",
        "Q26 (OE2): Realistic SAM and learning-curve assumptions prevent severe production bottlenecks and Work-In-Process (WIP) pileups.",
    ),
    (
        "Q27_OE3",
        "Q27 (OE3): Proper budget allocation for pre-production testing and quality control reduces rework and AQL inspection failures.",
    ),
    (
        "Q28_OE4",
        "Q28 (OE4): Accurate capacity-aligned costing enables the factory to meet planned production lead times smoothly.",
    ),
]

BS_ITEMS = [
    (
        "Q29_BS1",
        "Q29 (BS1): Accurate initial costing prevents us from requesting mid-order price increases or trim downgrades from buyers.",
    ),
    (
        "Q30_BS2",
        "Q30 (BS2): Reliable costing directly contributes to high On-Time, In-Full (OTIF) shipment performance and buyer trust.",
    ),
    (
        "Q31_BS3",
        "Q31 (BS3): Consistent costing accuracy helps our factory secure repeat seasonal orders and preferred ('A-tier') vendor status.",
    ),
]


def save_to_google_sheets(row_dict: dict) -> tuple[bool, str]:
    """Append a survey response row to Google Sheets using st.secrets['gcp_service_account']."""
    try:
        if "gcp_service_account" not in st.secrets or "gsheet" not in st.secrets:
            return False, "Google Sheets secrets not configured."

        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )
        client = gspread.authorize(creds)

        sheet_cfg = st.secrets["gsheet"]
        spreadsheet_url = sheet_cfg.get("spreadsheet_url", "")
        spreadsheet_name = sheet_cfg.get("spreadsheet_name", "")

        if spreadsheet_url:
            spreadsheet = client.open_by_url(spreadsheet_url)
        elif spreadsheet_name:
            spreadsheet = client.open(spreadsheet_name)
        else:
            return False, "Missing spreadsheet_url or spreadsheet_name in [gsheet] secrets."

        worksheet_name = sheet_cfg.get("worksheet_name", "Responses")
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name, rows=1000, cols=len(row_dict) + 5
            )

        headers = list(row_dict.keys())
        values = [str(v) if v is not None else "" for v in row_dict.values()]

        existing = worksheet.get_all_values()
        if not existing:
            worksheet.append_row(headers, value_input_option="USER_ENTERED")
        elif existing[0] != headers:
            worksheet.update("A1", [headers])

        worksheet.append_row(values, value_input_option="USER_ENTERED")
        return True, "Saved to Google Sheets."
    except Exception as exc:
        return False, f"Google Sheets error: {exc}"


def save_to_local_csv(row_dict: dict, csv_path: str = "rmg_survey_responses.csv") -> str:
    path = Path(csv_path)
    df_new = pd.DataFrame([row_dict])
    if path.exists():
        df_new.to_csv(path, mode="a", header=False, index=False)
    else:
        df_new.to_csv(path, mode="w", header=True, index=False)
    return str(path.resolve())


def render_likert_group(
    title: str, subtitle: str, items: list[tuple[str, str]], responses: dict
):
    st.subheader(title)
    st.caption(subtitle)
    for key, prompt in items:
        selected_label = st.radio(
            prompt,
            options=list(LIKERT_OPTIONS.values()),
            index=None,
            key=key,
        )
        if selected_label is not None:
            responses[key] = int(selected_label.split(" — ")[0])
        else:
            responses[key] = None


def main():
    st.title("Costing Accuracy in the Bangladesh RMG Industry")
    st.markdown(
        "This survey examines how pre-order costing accuracy impacts **apparel merchandising performance**, "
        "**factory profitability**, **order execution efficiency**, and **buyer satisfaction** in Bangladesh's "
        "Ready-Made Garment (RMG) sector. All responses are confidential and used solely for research."
    )

    # Section A: Informed Consent & Screening (Q1-Q2)
    st.header("Section A: Informed Consent & Screening")
    q1 = st.radio(
        "Q1. Informed Consent: Do you voluntarily agree to participate in this research survey?",
        options=["Yes, I agree to participate", "No, I do not consent"],
        index=None,
        key="Q1_Consent",
    )
    q2 = st.radio(
        "Q2. Are you currently working in the export-oriented RMG industry in Bangladesh with direct involvement in merchandising, costing, IE, production planning, finance/cost accounting, or factory operations?",
        options=["Yes", "No"],
        index=None,
        key="Q2_Screening",
    )

    if q1 == "No, I do not consent" or q2 == "No":
        st.warning(
            "Thank you for your time. This survey is intended for consenting practitioners currently "
            "working in Bangladesh's export-oriented RMG sector."
        )
        st.stop()

    if q1 is None or q2 is None:
        st.info("Please complete **Q1** and **Q2** to unlock the rest of the questionnaire.")
        st.stop()

    responses = {
        "Timestamp_UTC": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "Q1_Consent": q1,
        "Q2_Screening": q2,
    }

    with st.form("rmg_costing_survey_form", clear_on_submit=False):
        # Section B: Respondent & Factory Profile (Q3-Q10)
        st.header("Section B: Respondent & Factory Profile")

        responses["Q3_Role"] = st.selectbox(
            "Q3. What is your primary functional department/role?",
            options=[
                "-- Select --",
                "Apparel Merchandising (Executive / Senior Merchandiser / Manager)",
                "Industrial Engineering (IE) / Work Study / Production Planning & Control (PPC)",
                "Finance / Cost Accounting / Commercial",
                "Factory Operations / Production Management / Top Management",
                "Fabric, Trims & Accessories Sourcing / Supply Chain",
            ],
        )

        responses["Q4_Experience"] = st.selectbox(
            "Q4. How many years of total experience do you have in the RMG sector?",
            options=[
                "-- Select --",
                "Less than 2 years",
                "2 – 5 years",
                "6 – 10 years",
                "More than 10 years",
            ],
        )

        responses["Q5_Location"] = st.selectbox(
            "Q5. In which primary RMG hub is your factory or corporate office located?",
            options=[
                "-- Select --",
                "Dhaka (Mirpur, Uttara, Tejgaon, Banani, Gulshan, Cantonment)",
                "Gazipur / Tongi",
                "Savar / Ashulia / DEPZ",
                "Narayanganj / BSCIC",
                "Chattogram / CEPZ",
                "Other industrial area",
            ],
        )

        responses["Q6_Scale"] = st.selectbox(
            "Q6. What is the production scale of your factory (active sewing lines)?",
            options=[
                "-- Select --",
                "Small (< 10 sewing lines)",
                "Medium (10 – 25 sewing lines)",
                "Large (26 – 50 sewing lines)",
                "Very Large / Vertical Composite (> 50 sewing lines)",
            ],
        )

        responses["Q7_Product_Category"] = st.selectbox(
            "Q7. What is your factory's main product category?",
            options=[
                "-- Select --",
                "Knitwear (T-shirts, Polo shirts, Fleece, Activewear)",
                "Woven Tops & Bottoms (Shirts, Trousers, Formalwear)",
                "Denim",
                "Sweater / Flat-Knit",
                "Outerwear / Technical / Multi-Product",
            ],
        )

        responses["Q8_Costing_System"] = st.selectbox(
            "Q8. What is the primary system used to prepare pre-order garment cost sheets?",
            options=[
                "-- Select --",
                "Standalone Microsoft Excel / Manual spreadsheets",
                "Integrated ERP system (e.g., SAP, Oracle, FastReact, WFX, or custom ERP)",
                "Hybrid workflow (ERP database combined with manual Excel templates)",
                "Informal / historical rule-of-thumb estimation sheets",
            ],
        )

        responses["Q9_Post_Audit_Frequency"] = st.selectbox(
            "Q9. How frequently does your organization conduct a post-order cost audit comparing pre-costing estimates against actual post-shipment costs?",
            options=[
                "-- Select --",
                "Never",
                "Rarely (only when major losses occur)",
                "Occasionally (for selected styles or buyers)",
                "Regularly (for most or all completed orders)",
            ],
        )

        responses["Q10_Cost_Variance"] = st.selectbox(
            "Q10. On average, what is the typical variance between your pre-order estimated cost and actual post-production cost?",
            options=[
                "-- Select --",
                "Less than 1%",
                "1% – 3%",
                "3.1% – 5%",
                "More than 5%",
                "Not tracked / Unknown",
            ],
        )

        st.divider()

        # Sections C–G (Q11-Q31)
        likert_scale_note = (
            "Scale: 1 = Strongly Disagree | 2 = Disagree | 3 = Neutral | 4 = Agree | 5 = Strongly Agree"
        )
        render_likert_group(
            "Section C: Pre-Order Costing Accuracy (CA)", likert_scale_note, CA_ITEMS, responses
        )
        st.divider()
        render_likert_group(
            "Section D: Apparel Merchandising Performance (MP)", likert_scale_note, MP_ITEMS, responses
        )
        st.divider()
        render_likert_group(
            "Section E: Factory Profitability & Margin Protection (FP)", likert_scale_note, FP_ITEMS, responses
        )
        st.divider()
        render_likert_group(
            "Section F: Order Execution Efficiency (OE)", likert_scale_note, OE_ITEMS, responses
        )
        st.divider()
        render_likert_group(
            "Section G: Buyer Satisfaction & Retention (BS)", likert_scale_note, BS_ITEMS, responses
        )
        st.divider()

        # Section H: Diagnostic & Open-Ended Insight (Q32)
        st.header("Section H: Diagnostic & Open-Ended Insight")
        responses["Q32_Open_Insight"] = st.text_area(
            "Q32. Which single improvement in pre-order costing workflows (e.g., ERP integration, mandatory IE-merchandising sign-off, dynamic fabric wastage tracking, or post-order cost audits) would most improve profitability and execution in Bangladesh's RMG factories, and why?",
            placeholder="Share your practical perspective here (optional)...",
            height=120,
        )

        submitted = st.form_submit_button("Submit Survey Response", type="primary")

    if submitted:
        missing_selects = [
            k
            for k, v in responses.items()
            if k.startswith(
                ("Q3_", "Q4_", "Q5_", "Q6_", "Q7_", "Q8_", "Q9_", "Q10_")
            )
            and v == "-- Select --"
        ]
        likert_prefixes = (
            "Q11_", "Q12_", "Q13_", "Q14_", "Q15_",
            "Q16_", "Q17_", "Q18_", "Q19_", "Q20_",
            "Q21_", "Q22_", "Q23_", "Q24_", "Q25_",
            "Q26_", "Q27_", "Q28_", "Q29_", "Q30_", "Q31_",
        )
        missing_likert = [
            k
            for k, v in responses.items()
            if k.startswith(likert_prefixes) and v is None
        ]

        if missing_selects or missing_likert:
            st.error(
                f"Please answer all required questions before submitting. "
                f"Missing profile items: {len(missing_selects)} | Missing Likert items: {len(missing_likert)}"
            )
            st.stop()

        gs_ok, gs_msg = save_to_google_sheets(responses)
        csv_path = save_to_local_csv(responses)

        if gs_ok:
            st.success("Thank you! Your response has been recorded in Google Sheets.")
        else:
            st.success(f"Thank you! Your response has been saved locally ({csv_path}).")
            st.caption(gs_msg)


if __name__ == "__main__":
    main()
