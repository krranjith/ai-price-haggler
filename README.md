# PriceHaggler

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-2.3-lightgrey?logo=flask)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?logo=openai)
![Docker](https://img.shields.io/badge/Docker-containerized-2496ED?logo=docker)

**AI-powered receipt OCR that turns grocery receipts into a structured price database.**

Upload a photo of any grocery receipt and PriceHaggler extracts every line item — name, quantity, unit, and price — using GPT-4o Vision, standardizes the data with fuzzy matching, and appends it to a Google Sheet for long-term price tracking.

---

## Architecture

```
Receipt Image (JPG/PNG)
        │
        ▼
  Flask REST API  ──►  POST /extract_receipt
        │
        ▼
  GPT-4o Vision  ──►  Structured JSON Extraction
        │               (strict JSON schema, enum-validated units)
        ▼
  Fuzzy Name Matching
        │               Two-tier token-set matching:
        │               1. Store-scoped  (finds canonical item names within store)
        │               2. Global fallback (cross-store normalization)
        ▼
  Date Parsing + Deduplication
        │               Normalizes date formats, removes rows already in DB
        ▼
  Google Sheets (price database)
```

---

## Features

- **GPT-4o Vision extraction** with strict JSON schema output — enforces item name, store, quantity, unit (enum), unit price, total price, and purchase date
- **Two-tier fuzzy token-set matching** normalizes item and store names against the existing database (store-scoped first, global fallback)
- **Prompt caching** reduces OpenAI API costs on repeated calls; logs cached token counts
- **Exact deduplication** before every write — safe to re-upload receipts without double-counting
- **Google Sheets as cloud database** via service account authentication — no extra infrastructure needed
- **Dockerized** with built-in health checks, ready for cloud deployment

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Server | Flask 2.3 |
| AI / Vision | OpenAI GPT-4o-mini |
| Data Storage | Google Sheets API v4 |
| Name Normalization | Custom token-set fuzzy matching |
| Containerization | Docker (Python 3.11-slim) |
| Auth | Google Service Account (JSON credentials) |

---

## Project Structure

```
PriceHaggler/
├── src/
│   ├── __init__.py            # Flask app factory, env validation
│   ├── run.py                 # Entry point
│   ├── routes/
│   │   └── routes.py          # API endpoint definitions
│   ├── service/
│   │   ├── openAIcalls.py     # GPT-4o Vision calls, prompt caching
│   │   ├── Prompts.py         # System prompts and strict JSON schema
│   │   ├── fuzzyNameMatch.py  # Two-tier token-set fuzzy matching
│   │   ├── formatData.py      # Date parsing, column filtering, dedup
│   │   └── google_api.py      # Google Sheets read/write
│   ├── upload_client.py       # Client helper for POSTing images
│   └── sendimage_64.py        # Standalone test script
├── Dockerfile
├── requirements.txt
└── .env                       # API keys (not committed)
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- OpenAI API key
- Google Cloud service account with Sheets API access ([setup guide](https://developers.google.com/workspace/guides/create-credentials#service-account))

### Install

```bash
git clone https://github.com/your-username/PriceHaggler.git
cd PriceHaggler
pip install -r requirements.txt
```

### Configure environment

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-...
GOOGLE_APPLICATION_CREDENTIALS=/path/to/googleapi.json
SPREADSHEET_ID=your-google-sheet-id
SHEET_NAME=Sheet1
```

Place your Google service account JSON at the path above and share your target Google Sheet with the service account email.

### Run (Flask)

```bash
python src/run.py
```

### Run (Docker)

```bash
docker build -t pricehaggler .
docker run -p 5000:5000 --env-file .env pricehaggler
```

### Test

```bash
python src/upload_client.py --image /path/to/receipt.jpg
```

---

## How It Works

**1. Upload a receipt**

```
POST /extract_receipt
Content-Type: multipart/form-data
Body: image=<receipt.jpg>
```

**2. GPT-4o extracts structured data**

The receipt image is base64-encoded and sent to GPT-4o with a strict JSON schema. The model returns a validated list of line items:

```json
{
  "items": [
    {
      "Item": "Organic Whole Milk",
      "Store": "Whole Foods",
      "Qty": 1,
      "Unit": "each",
      "Total Paid": 5.99,
      "Unit Price": 5.99,
      "Purchase Date": "2024-03-15"
    },
    {
      "Item": "Teriyaki Sauce",
      "Store": "Whole Foods",
      "Qty": 1,
      "Unit": "fl oz",
      "Total Paid": 4.49,
      "Unit Price": 0.28,
      "Purchase Date": "2024-03-15"
    }
  ]
}
```

**3. Fuzzy matching standardizes names**

Token-set matching compares new item names against the existing database. "TERI SAUCE" from a receipt matches the canonical "Teriyaki Sauce" already in the sheet. Store names are normalized the same way.

**4. Deduplication + write to Google Sheets**

New rows are matched against existing entries on all 7 fields. Only genuinely new records are appended — re-uploading a receipt is always safe.

---

## Future Improvements

- **Price tag support** — infrastructure and prompts are already in place (`upload_type="pricetag"`)
- **Frontend / mobile client** — CORS is already enabled for browser-based uploads
- **Unit tests** for fuzzy matching and data formatting logic
- **Structured logging** to replace print statements
- **Price trend analysis** — query cheapest store per item over time

---

## License

MIT
