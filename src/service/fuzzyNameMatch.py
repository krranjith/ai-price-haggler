import re
import math
from typing import Any, Dict, List, Optional


# -------------------- HELPERS --------------------
# JS Math.round equivalent (0.5 -> 1, 1.5 -> 2)
def js_round(x: float) -> int:
    return int(math.floor(x + 0.5))


# For matching: remove . , - / and remove ONLY standalone number tokens (e.g., "3140")
# but keep alphanumeric like "D3", "2L", "B12"
def normalize(s: Any) -> str:
    if s is None:
        return ""
    s = str(s).strip().lower()
    s = s.replace("’", "'")
    s = s.replace("&", " and ")
    s = re.sub(r"[.,\-\/]", " ", s)          # remove . , - /
    s = re.sub(r"[^a-z0-9\s]", " ", s)       # keep letters + digits + spaces
    s = re.sub(r"\b\d+\b", " ", s)           # remove ONLY standalone number tokens
    s = re.sub(r"\s+", " ", s).strip()
    return s


# Clean strings you actually store/append (same rule as normalize in JS cleanRaw)
def clean_raw(v: Any) -> str:
    s = str("" if v is None else v).strip().lower()
    s = re.sub(r"[.,\-\/]", " ", s)          # remove . , - /
    s = re.sub(r"[^a-z0-9\s]", " ", s)       # keep letters + digits + spaces
    s = re.sub(r"\b\d+\b", " ", s)           # remove ONLY standalone number tokens
    s = re.sub(r"\s+", " ", s).strip()
    return s


# Convert a cleaned string to Title Case ("chicken breast" -> "Chicken Breast")
def to_camel_case_title(s: Any) -> str:
    parts = str("" if s is None else s).strip().split()
    return " ".join(w[:1].upper() + w[1:] for w in parts if w)


# Token-set overlap score (0..100)
def token_set_score(a: Any, b: Any) -> int:
    A = {t for t in normalize(a).split(" ") if t}
    B = {t for t in normalize(b).split(" ") if t}
    if not A or not B:
        return 0

    inter = sum(1 for t in A if t in B)
    score = (2 * inter * 100) / (len(A) + len(B))
    return js_round(score)


def best_match(query: str, choices: List[str], min_score: int) -> Dict[str, Any]:
    best: Optional[str] = None
    best_score = 0

    for c in choices:
        s = token_set_score(query, c)
        if s > best_score:
            best_score = s
            best = c

    if best_score >= min_score:
        return {"match": best, "score": best_score}
    return {"match": None, "score": best_score}


def unique_preserve_order(seq: List[Any]) -> List[Any]:
    # JS Set([...]) preserves insertion order; this matches that behavior
    return list(dict.fromkeys(seq))


# -------------------- MAIN: FUZZY STANDARDIZATION --------------------
def standardize_formatted_response(
    formatted_response: List[Dict[str, Any]],
    existing_data: List[Dict[str, Any]],
    store_min: int = 30,
    item_min: int = 50,
) -> List[Dict[str, Any]]:
    """
    Fuzzy-name logic on formatted_response based on existing_data as reference.

    Expected row keys (same as your JS):
      - Item, Store, Qty, Unit, Total_Paid, Unit_Price, Purchase_Date
    Extra keys are preserved.

    Returns: list of standardized rows (plain dicts), where:
      - Item / Store are overwritten with standardized values
      - Item is Title Cased at the end
      - Adds Store_Raw, Item_Raw, Store_Std, Item_Std, match scores, and scope
    """

    # -------------------- CANONICAL LISTS --------------------
    canonical_stores = unique_preserve_order(
        [r.get("Store") for r in existing_data if r.get("Store")]
    )
    canonical_items = unique_preserve_order(
        [r.get("Item") for r in existing_data if r.get("Item")]
    )

    # Store -> Items mapping (for scoped matching)
    store_to_items: Dict[str, set] = {}
    for r in existing_data:
        store = r.get("Store")
        item = r.get("Item")
        if not store or not item:
            continue
        store_to_items.setdefault(store, set()).add(item)

    # Convert sets to lists (like JS does at the end)
    store_to_items_list: Dict[str, List[str]] = {k: list(v) for k, v in store_to_items.items()}

    # -------------------- STANDARDIZE --------------------
    standardized: List[Dict[str, Any]] = []

    for r in formatted_response:
        raw_store = clean_raw(r.get("Store"))
        raw_item = clean_raw(r.get("Item"))

        # 1) Match Store first
        s = best_match(raw_store, canonical_stores, store_min)
        store_std = s["match"] if s["match"] is not None else raw_store

        # 2) Match Item: prefer within matched store; fallback global
        scoped_choices = store_to_items_list.get(store_std, [])
        i1 = best_match(raw_item, scoped_choices, item_min)

        item_std = raw_item
        item_score = i1["score"]
        scope = "no-match"

        if i1["match"] is not None:
            item_std = i1["match"]
            item_score = i1["score"]
            scope = "store-scoped"
        else:
            i2 = best_match(raw_item, canonical_items, item_min)
            if i2["match"] is not None:
                item_std = i2["match"]
                item_score = i2["score"]
                scope = "global"
            else:
                item_score = max(i1["score"], i2["score"])
                scope = "no-match"

        # ✅ FINAL Item names Title Case
        item_final = to_camel_case_title(item_std)
        store_final = store_std  # keep as-is; title-case if you want

        out = dict(r)  # preserve all original fields
        out.update(
            {
                "Store_Raw": raw_store,
                "Item_Raw": raw_item,
                "Store_Std": store_final,
                "Item_Std": item_final,
                "Store_Match_Score": s["score"],
                "Item_Match_Score": item_score,
                "Item_Match_Scope": scope,
                # overwrite the actual fields you will append/save
                "Store": store_final,
                "Item": item_final,
            }
        )
        standardized.append(out)

    return standardized


# -------------------- OPTIONAL: n8n-style wrapper --------------------
def to_n8n_items(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """If you need n8n Python node output shape."""
    return [{"json": r} for r in rows]