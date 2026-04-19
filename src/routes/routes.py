import os
import json
import base64
from flask import Blueprint, request, jsonify
from service.openAIcalls import convert_ai_to_sheet_rows, get_openai, execute_ai_conversation 
from service.Prompts import PROMPTS
from service.google_api import read_sheet,write_to_sheet
from service.fuzzyNameMatch import standardize_formatted_response
from service.formatData import remove_existing_rows, standardize_dates_and_filter
from service.formatData import standardize_dates_and_filter

bp = Blueprint('main', __name__)
upload_type = "receipt"  # or "pricetag"

@bp.route('/extract_receipt', methods=['POST'])
def extract_from_image(upload_type="receipt"):
    if "image" not in request.files or upload_type not in ["receipt", "pricetag"]:
        return jsonify({"error": "No image file provided or invalid upload type"}), 400

    image = request.files["image"]
    if not image or image.filename == "" or upload_type not in ["receipt", "pricetag"]:
        return jsonify({"error": "No selected file"}), 400

    try:
        base64_image = base64.b64encode(image.read()).decode("utf-8")
        mime = image.mimetype or "image/jpeg"
        data_url = f"data:{mime};base64,{base64_image}"

        if upload_type == "receipt":
            input_prompt = PROMPTS["receipt_USER_MSG"]
            system_prompt = PROMPTS["receipt_SYSTEM_MSG"]  
            schema = PROMPTS["receipt_SCHEMA"]
        elif upload_type == "pricetag":
            input_prompt = PROMPTS["pricetag_USER_MSG"]
            system_prompt = PROMPTS["pricetag_SYSTEM_MSG"]
            schema = PROMPTS["pricetag_SCHEMA"]
    
        response = execute_ai_conversation(input=[
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": system_prompt}],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": input_prompt},
                        {"type": "input_image", "image_url": data_url},
                    ],
                },
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "receipt_items",
                    "strict": True,
                    "schema": schema,
                }
            } 
        )
        print("AI response:", response)
        formatted_response = convert_ai_to_sheet_rows(response)
        print("Formatted response for Google Sheets:", formatted_response)  # Debug print to see the formatted response
        existing_data = read_sheet()  # Get existing data from Google Sheet
        print("Existing data from Google Sheet:", existing_data)  # Debug print to see the existing data
        standardized_response = standardize_formatted_response(formatted_response, existing_data)  # Fuzzy standardization
        print("Standardized response after fuzzy matching:", standardized_response)  # Debug print to see the standardized response
        standardized_new_data =standardize_dates_and_filter(standardized_response)  # Standardize dates and filter columns
        print("Standardized new data after date formatting and filtering:", standardized_new_data)  # Debug print to see the standardized new data after date formatting and filtering
        final_new_data = remove_existing_rows(standardized_new_data, existing_data)  # Remove rows that already exist in the sheet
        print("Final new data to write to Google Sheet (after removing existing rows):", final_new_data)  # Debug print to see the final new data that will be written to Google Sheet
        write_to_sheet(final_new_data)  # Write the final new data to Google Sheet
        return final_new_data, 200

    except json.JSONDecodeError:
        return jsonify({"error": "Model output was not valid JSON", "raw": getattr(response, "output_text", "")}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500