import os
import json
from typing import Any, Dict, List
from datetime import datetime, date
import re
from typing import Any, Dict, List, Optional


# -------------------- HELPERS (same logic as prior step) --------------------
def is_empty(v: Any) -> bool:
    return v is None or str(v).strip() == ""


def format_mdy(d: date) -> str:
    return f"{d.month}/{d.day}/{d.year}"  # no zero-padding (matches JS)


def parse_date_any(x: Any) -> Optional[date]:
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x

    # JS Date(number) expects milliseconds since epoch
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        try:
            return datetime.fromtimestamp(x / 1000.0).date()
        except Exception:
            return None

    s0 = str(x).strip()
    if not s0:
        return None

    s = s0.replace(".", "/").replace("-", "/")

    m = re.match(r"^(\d{4})/(\d{1,2})/(\d{1,2})$", s)  # YYYY/MM/DD
    if m:
        y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, da)
        except ValueError:
            return None

    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)  # MM/DD/YYYY
    if m:
        mo, da, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, da)
        except ValueError:
            return None

    # Best-effort fallback similar to "new Date(s0)"
    for fmt in (
        "%Y/%m/%d",
        "%m/%d/%Y",
        "%Y-%m-%d",
        "%m-%d-%Y",
        "%Y.%m.%d",
        "%m.%d.%Y",
        "%b %d %Y",
        "%B %d %Y",
        "%Y/%m/%d %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%m-%d-%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(s0, fmt).date()
        except Exception:
            pass

    return None


# -------------------- MAIN: date standardize + keep only columns --------------------
KEEP_COLS = [
    "Item",
    "Store",
    "Qty",
    "Unit",
    "Total_Paid",
    "Unit_Price",
    "Purchase_Date",
]


def standardize_dates_and_filter(standardized_response: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Input: standardized_response (list of dicts).
    Output: list of {"json": <filtered_row>} with Purchase_Date standardized
            and only KEEP_COLS retained.
    """
    today_str = format_mdy(date.today())  # local today

    out_items: List[Dict[str, Any]] = []

    for row in standardized_response:
        # --- standardize Purchase_Date (mutating like JS) ---
        if is_empty(row.get("Purchase_Date")):
            row["Purchase_Date_Std"] = today_str
            row["Purchase_Date_Status"] = "filled_today"
        else:
            parsed = parse_date_any(row.get("Purchase_Date"))
            if parsed:
                row["Purchase_Date_Std"] = format_mdy(parsed)
                row["Purchase_Date_Status"] = "standardized"
            else:
                row["Purchase_Date_Std"] = str(row.get("Purchase_Date")).strip()
                row["Purchase_Date_Status"] = "unparsed_kept_original"

        row["Purchase_Date"] = row["Purchase_Date_Std"]

        # --- keep only the relevant columns ---
        filtered = {k: row.get(k) for k in KEEP_COLS}

        out_items.append(filtered)

    return out_items


from typing import Any, Dict, List, Tuple


def _norm_key(v: Any) -> str:
    """
    Normalize values for equality checks.
    - strings: trimmed
    - None: ""
    - numbers: keep numeric string form
    """
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    return str(v)


def _row_key(row: Dict[str, Any]) -> Tuple[str, str, str, str, str, str, str]:
    """
    Key on the 7 relevant columns (same columns you kept):
    Item, Store, Qty, Unit, Total_Paid, Unit_Price, Purchase_Date
    """
    return (
        _norm_key(row.get("Item")),
        _norm_key(row.get("Store")),
        _norm_key(row.get("Qty")),
        _norm_key(row.get("Unit")),
        _norm_key(row.get("Total_Paid")),
        _norm_key(row.get("Unit_Price")),
        _norm_key(row.get("Purchase_Date")),
    )


def remove_existing_rows(
    standardized_new_data: List[Dict[str, Any]],
    existing_data: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Remove any row from standardized_new_data that is already present in existing_data,
    using exact-match on the 7 relevant columns.

    Inputs are plain dict rows (not n8n {"json": ...} wrappers).
    Returns filtered rows (plain dicts).
    """
    existing_keys = {_row_key(r) for r in existing_data}
    return [r for r in standardized_new_data if _row_key(r) not in existing_keys]

from typing import Any, Dict, Iterable, List

def unwrap_n8n_items(items: Iterable[Any], key: str = "json") -> List[Dict[str, Any]]:
    """
    Unwrap n8n-style items: {"json": {...}} -> {...}
    Leaves already-plain dict rows as-is.
    Filters out non-dict rows (optional: you can raise instead).
    """
    normalized: List[Dict[str, Any]] = []

    for r in items:
        if isinstance(r, dict) and isinstance(r.get(key), dict):
            normalized.append(r[key])          # n8n item
        elif isinstance(r, dict):
            normalized.append(r)               # already plain dict
        else:
            # If you'd rather fail fast, replace with:
            # raise TypeError(f"Expected dict or {{'{key}': dict}}, got: {type(r).__name__}")
            continue

    return normalized