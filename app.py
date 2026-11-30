import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

# Page Config
st.set_page_config(
    page_title="RMG Costing Accuracy Survey & Admin Portal",
    page_icon="📋",
    layout="wide"
)

# Google Sheets Connection using gspread & secrets with automated key cleaning
def get_gsheet_client():
    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    raw_key = st.secrets["connections"]["gsheets"]["private_key"]
    if "\\n" in raw_key:
        formatted_key = raw_key.replace("\\n", "\n")
    else:
        formatted_key = raw_key

    creds_dict = {
        "type": st.secrets["connections"]["gsheets"]["type"],
        "project_id": st.secrets["connections"]["gsheets"]["project_id"],
        "private_key_id": st.secrets["connections"]["gsheets"]["private_key_id"],
        "private_key": formatted_key,
        "client_email": st.secrets["connections"]["gsheets"]["client_email"],
        "client_id": st.secrets["connections"]["gsheets"]["client_id"],
        "auth_uri": st.secrets["connections"]["gsheets"]["auth_uri"],
        "token_uri": st.secrets["connections"]["gsheets"]["token_uri"],
        "auth_provider_x509_cert_url": st.secrets["connections"]["gsheets"]["auth_provider_x509_cert_url"],
        "client_x509_cert_url": st.secrets["connections"]["gsheets"]["client_x509_cert_url"],
        "universe_domain": st.secrets["connections"]["gsheets"].get("universe_domain", "googleapis.com")
    }
    
    creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    client = gspread.authorize(creds)
    return client

# Spreadsheet URL
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1UnDMS2Ko5XGS8Fu4CugtV1lKhCTNQ8BVKEA5HCGmPFQ/edit"

def load_data_from_sheet():
    try:
        client = get_gsheet_client()
        sheet = client.open_by_url(SPREADSHEET_URL).sheet1
        data = sheet.get_all_records()
        return pd.DataFrame(data)
    except Exception:
        return pd.DataFrame()

def save_data_to_sheet(new_row_df):
    try:
        client = get_gsheet_client()
        sheet = client.open_by_url(SPREADSHEET_URL).sheet1
        
        headers = list(new_row_df.columns)
        existing = sheet.get_all_values()
        if not existing:
            sheet.append_row(headers)
        elif existing[0] != headers:
            sheet.update("A1", [headers])

        raw_values = [val.item() if hasattr(val, "item") else val for val in new_row_df.iloc[0]]
        row_values = ["" if pd.isna(v) else v for v in raw_values]
        
        sheet.append_row(row_values)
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
    5: "5 - Strongly Agree"
}

IMPACT_LABELS = {
    1: "1 - Very Low Impact / Rarely",
    2: "2 - Low Impact",
    3: "3 - Moderate Impact",
    4: "4 - High Impact",
    5: "5 - Severe / Critical Impact"
}

st.title("Impact of Costing Accuracy in RMG Industry Survey")
st
