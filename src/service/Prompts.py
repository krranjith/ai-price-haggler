PROMPTS = {
    "receipt_SYSTEM_MSG": ("You are a high-accuracy grocery receipt extraction engine. "
    "Output must follow the provided JSON schema exactly."),
    "receipt_USER_MSG": ("Read the receipt image and extract purchased line items.\n\n"
    "Populate one object per purchased item with: Item, Store, Qty, Unit, Total Paid, Unit Price, Purchase Date\n\n"
    "Rules:\n"
    "- Skip any line if you cannot produce a human-readable Item name. Expand abbreviations when confident "
    '(e.g., "TERI SAUCE" -> "Teriyaki Sauce").\n'
    '- Store: receipt store name else "".\n'
    '- Purchase Date: YYYY-MM-DD else "".\n'
    "- Qty is numeric.\n"
    "- Unit must be one of: each, oz, lb, g, kg, ml, l, fl oz, ct, dozen.\n"
    '- Default packaged items to Qty=1 and Unit="each" unless multiples/weight clearly shown.\n'
    "- Total Paid: numeric final line total for that item. Ignore subtotal/tax/payment lines.\n"
    "- Unit Price normalization:\n"
    '  - If Unit="oz", Unit Price must be $/oz (convert $/lb to $/oz by dividing by 16 when needed).\n'
    "  - Otherwise Unit Price = Total Paid / Qty.\n"
    "- Round Unit Price to 2 decimals."),
    "receipt_SCHEMA": ({
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "Item": {"type": "string"},
                    "Store": {"type": "string"},
                    "Qty": {"type": "number"},
                    "Unit": {
                        "type": "string",
                        "enum": ["each", "oz", "lb", "g", "kg", "ml", "l", "fl oz", "ct", "dozen"],
                    },
                    "Total Paid": {"type": "number"},
                    "Unit Price": {"type": "number"},
                    "Purchase Date": {
                        "type": "string",
                        "pattern": r"^$|^\d{4}-\d{2}-\d{2}$",
                    },
                },
                "required": ["Item", "Store", "Qty", "Unit", "Total Paid", "Unit Price", "Purchase Date"],
            },
        }
    },
    "required": ["items"],
})
      
}