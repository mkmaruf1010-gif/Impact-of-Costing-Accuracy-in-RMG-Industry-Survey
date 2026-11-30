from datetime import datetime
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
    ("Q11_CA1", "Q11 (CA1): Fabric consumption (GSM, CAD marker efficiency, and shrinkage/wastage allowances) is calculated accurately before quoting FOB prices."),
    ("Q12_CA2", "Q12 (CA2): Standard Allowed Minutes (SAM) and realistic style-specific line efficiency rates are verified with Industrial Engineering (IE) during pre-costing."),
    ("Q13_CA3", "Q13 (CA3): Trims, accessories, packaging, and Minimum Order Quantity (MOQ) surcharges are fully captured in initial cost sheets."),
    ("Q14_CA4", "Q14 (CA4): Factory overheads (utilities, compliance, commercial charges, and financing costs) are systematically allocated rather than guessed."),
    ("Q15_CA5", "Q15 (CA5): Final actual production costs closely match initial pre-order cost estimates."),
]

MP_ITEMS = [
    ("Q16_MP1", "Q16 (MP1): Accurate pre-costing enables merchandisers to submit competitive FOB quotes within tight buyer turnaround deadlines."),
    ("Q17_MP2", "Q17 (MP2): Data-backed cost breakdowns strengthen merchandisers' positions during open-book costing negotiations with buyers."),
    ("Q18_MP3", "Q18 (MP3): Our factory rarely loses profitable buyer tenders due to arbitrary 'safety buffers' inflating quoted prices."),
    ("Q19_MP4", "Q19 (MP4): Standardized costing templates improve coordination between merchandising, IE, sourcing, and finance teams."),
    ("Q20_MP5", "Q20 (MP5): Accurate pre-costing reduces time wasted on repeated cost revisions and unapproved quote resubmissions."),
]

FP_ITEMS = [
    ("Q21_FP1", "Q21 (FP1): Accurate pre-order costing consistently protects our targeted net profit margin per order."),
    ("Q22_FP2", "Q22 (FP2): Precise BOM and wastage allowances minimize unbudgeted fabric and trim re-procurement costs."),
    ("Q23_FP3", "Q23 (FP3): Realistic CM and SAM estimates reduce unbudgeted off-day overtime and emergency air-freight penalties."),
    ("Q24_FP4", "Q24 (FP4): Accurate overhead allocation prevents complex or small-batch styles from generating hidden financial losses."),
]

OE_ITEMS = [
    ("Q25_OE1", "Q25 (OE1): Accurate pre-costing BOM data ensures raw materials arrive on time without causing sewing line stoppages."),
    ("Q26_OE2", "Q26 (OE2): Realistic SAM and learning-curve assumptions prevent severe production bottlenecks and Work-In-Process (WIP) pileups."),
    ("Q27_OE3", "Q27 (OE3): Proper budget allocation for pre-production testing and quality control reduces rework and AQL inspection failures."),
    ("Q28_OE4", "Q28 (OE4): Accurate capacity-aligned costing enables the factory to meet planned production lead times smoothly."),
]

BS_ITEMS = [
    ("Q29_BS1", "Q29 (BS1): Accurate initial costing prevents us from requesting mid-order price increases or trim downgrades from buyers."),
    ("Q30_BS2", "Q30 (BS2): Reliable costing directly contributes to high On-Time, In-Full (OTIF) shipment performance and buyer trust."),
    ("Q31_BS3", "Q31 (BS3): Consistent costing accuracy helps our factory secure repeat seasonal orders and preferred ('A-tier') vendor status."),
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
        if "spreadsheet_url" in sheet_cfg and sheet_cfg["spreadsheet_url"]:
            spreadsheet = client.open_by_url(sheet_cfg["spreadsheet_url"])
        else:
            spreadsheet = client.open(sheet_cfg["spreadsheet_name"])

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
            worksheet.append_row(headers, value_input_
