import os
from dotenv import load_dotenv
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
SHEET_NAME = os.getenv("SHEET_NAME", "Sheet3")

if not SERVICE_ACCOUNT_FILE:
    raise EnvironmentError("GOOGLE_APPLICATION_CREDENTIALS is not set.")
if not SPREADSHEET_ID:
    raise EnvironmentError("SPREADSHEET_ID is not set.")

creds = Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE, scopes=SCOPES
)
service = build("sheets", "v4", credentials=creds)

# READ
def read_sheet(spreadsheetId = SPREADSHEET_ID, SHEET_NAME =  SHEET_NAME):
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheetId,
        range=SHEET_NAME
    ).execute()
    #print("Read result:", result)  # Debug print to see the raw API response

    #convert the data into a list of dicts with keys matching the header row
    values = result.get("values", [])
    if not values:
        print("No data found in the sheet.")
        return []
    header = values[0]
    data_rows = values[1:]
    result = []
    for row in data_rows:
        row_dict = {header[i]: row[i] if i < len(row) else "" for i in range(len(header))}
        result.append(row_dict)

    return result

#write data to sheet
from googleapiclient.errors import HttpError

def write_to_sheet(final_new_data, service=service, spreadsheet_id: str = SPREADSHEET_ID, sheet_name: str=SHEET_NAME):
    if not final_new_data:
        print("No data to append.")
        return None

    try:
        # 1) Read header row (assumes headers are in row 1)
        header_range = f"{sheet_name}!1:1"
        header_resp = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=header_range
        ).execute()

        header_values = header_resp.get("values", [])
        if not header_values or not header_values[0]:
            raise ValueError(f"No header row found in {sheet_name} row 1.")

        header = header_values[0]  # ["Item","Store","Qty","Unit","Total_Paid","Unit_Price","Purchase_Date"]

        # 2) Unwrap n8n-style items: {"json": {...}} -> {...}
        normalized = []
        for r in final_new_data:
            if isinstance(r, dict) and "json" in r and isinstance(r["json"], dict):
                normalized.append(r["json"])
            else:
                normalized.append(r)  # already a plain dict

        # 3) Build rows aligned to header order
        rows_to_append = [[row.get(col, "") for col in header] for row in normalized]

        # 4) Append rows
        result = service.spreadsheets().values().append(
            spreadsheetId=spreadsheet_id,
            range=f"{sheet_name}!A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": rows_to_append},
        ).execute()

        updates = result.get("updates", {})
        print(f"Appended {len(rows_to_append)} row(s). Updated cells: {updates.get('updatedCells')}")
        return result

    except HttpError as e:
        raise RuntimeError(f"Google Sheets API error: {e}") from e