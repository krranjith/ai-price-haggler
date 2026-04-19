from openai import OpenAI
import os
from service.Prompts import PROMPTS
import json

def get_openai():
    """
    Initializes and returns an OpenAI instance.

    Returns:
        OpenAI: An instance of the OpenAI class.
    """
    api_key = os.getenv('OPENAI_API_KEY')

    if not api_key:
        print("No API key was found - please head over to the troubleshooting notebook in this folder to identify & fix!")
        return None
    elif not api_key.startswith("sk-proj-"):
        print("An API key was found, but it doesn't start sk-proj-; please check you're using the right key - see troubleshooting notebook")
        return None
    elif api_key.strip() != api_key:
        print("An API key was found, but it looks like it might have space or tab characters at the start or end - please remove them - see troubleshooting notebook")
        return None
    else:
        print("API key found and looks good so far!")

    return OpenAI()

def execute_ai_conversation(input, text, model="gpt-4o-mini"):
    client = get_openai()
    try:
        # Call the OpenAI API
        response = client.responses.create(   
            input=input,
            text=text,
            model=model,
            max_output_tokens=None,
            prompt_cache_key="receipt-extract-v1",

        )
        usage = response.usage
        print(f"model: {model}")
        print(f"usage.input_tokens: {usage.input_tokens}")
        print(f"usage.output_tokens: {usage.output_tokens}")
        print(f"usage.total_tokens: {usage.total_tokens}")
        print(f"usage.input_tokens_details.cached_tokens: {usage.input_tokens_details.cached_tokens}")
        #print("AI response:", response.output_text) 
         # Log the AI response for debugging
        return response.output_text
 
    except Exception as e:
        raise RuntimeError(f"Error calling OpenAI API: {str(e)}")
    


from datetime import datetime

def to_sheet_date(date_str: str) -> str:
    """Convert YYYY-MM-DD -> m/d/YYYY (no leading zeros)."""
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return f"{dt.month}/{dt.day}/{dt.year}"
    except ValueError:
        return date_str  # leave as-is if unexpected format

def convert_ai_to_sheet_rows(raw: str) -> list[dict]:
    """
    Input: raw JSON string from AI response
    Output: list of dicts in Google Sheet schema
    """
    data = json.loads(raw)
    out = []

    for it in data.get("items", []):
        row = {
            "Item": str(it.get("Item", "")).strip(),
            "Store": str(it.get("Store", "")).strip(),
            "Qty": "" if it.get("Qty") is None else str(it.get("Qty")),
            "Unit": str(it.get("Unit", "")).strip(),
            "Total_Paid": "" if it.get("Total Paid") is None else str(it.get("Total Paid")),
            "Unit_Price": "" if it.get("Unit Price") is None else str(it.get("Unit Price")),
            "Purchase_Date": to_sheet_date(str(it.get("Purchase Date", "")).strip()),
        }
        out.append(row)

    return out