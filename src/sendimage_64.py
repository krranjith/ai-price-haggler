import base64
import requests
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)
api_key = os.getenv("OPENAI_API_KEY") 

client = OpenAI()

# 1. Function to encode the local image
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# 2. Prepare the image and request
base64_image = encode_image(r"C:\Users\kr10\Downloads\receipt.jpg")

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Extract data from this receipt and give me the total amount spent, the date of purchase, and the items bought. Here is the receipt data"},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpg;base64,{base64_image}"}
                }
            ]
        }
    ]
)

# 3. Print the text output
print(response.choices[0].message.content)

# Access individual metrics
print(f"Prompt tokens: {response.usage.prompt_tokens}")
print(f"Completion tokens: {response.usage.completion_tokens}")
print(f"Total tokens: {response.usage.total_tokens}")
