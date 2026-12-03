"""
extract_zepto.py  —  Quick-Commerce data extraction  (Zepto ONLY)
===================================================================
This file knows how to talk to ZEPTO, and only Zepto. Blinkit has its
own file, extract_blinkit.py, with its own endpoint/headers/parsing.

>>> NEW: headers/cookies now load from a saved cURL file, not hardcoded <<<
Same idea as extract_blinkit.py: instead of hand-editing HEADERS every
time your token expires, this file loads from a .txt file. When your
token expires: re-copy the cURL, paste over the old file, rerun. Done.

>>> IMPORTANT ZEPTO-SPECIFIC WRINKLE <<<
Unlike Blinkit (where pincode is just a query param you can swap freely),
Zepto ties your location to specific header values — store_id, store_ids,
store_etas — that get baked in at the moment you capture the cURL in your
browser. Switching pincodes for Zepto isn't as simple as changing one
variable; it requires a SEPARATE cURL capture per pincode, because the
store_id itself is tied to whichever pincode was active in the browser
when you copied it.

To support this, this file looks for a PINCODE-SPECIFIC cURL file first
(curls/curl_zepto_<pincode>.txt), and falls back to the generic
curls/curl_zepto.txt if no pincode-specific file exists yet. So:
  - Right now, with only one capture, everything uses curl_zepto.txt.
  - Later, capture one cURL per pincode (set delivery to Saket, capture;
    switch to Dwarka, capture; etc.) and save each as
    curl_zepto_110017.txt, curl_zepto_110075.txt, curl_zepto_110085.txt.
  - No code changes needed when you add those — this file finds them
    automatically by pincode.

>>> CONFIRMED response shape — found by hand <<<
  raw_json["layout"] -> list of widgets
  widget["data"]["resolver"]["data"]["items"] -> product list
  item["productResponse"]["product"]           -> name, brand, id
  item["productResponse"]["productVariant"]    -> pack size, rating, id
  item["productResponse"]["mrp"/"sellingPrice"/"discountedSellingPrice"]
          -> all in PAISE, divide by 100 for rupees

>>> STILL AN OPEN QUESTION <<<
  Check whether "selling_price" and "discounted_price" ever differ for
  the same product — that decides which one is your project's true
  "price" column.
"""

import json
import os
import re                  # lets us pull a value out of a URL string, if needed
import time                 # lets us pause between requests (be polite to servers)
from datetime import datetime

from curl_parser import load_curl_config
from http_client import do_request   # browser-impersonating client (see http_client.py)


_HERE = os.path.dirname(os.path.abspath(__file__))
_CURLS_DIR = os.path.join(_HERE, "curls")

# Cache of already-loaded configs, keyed by pincode, so we don't
# re-read/re-parse the same file on every single product request.
_config_cache = {}


def _load_config_for_pincode(pincode):
    """
    Try a pincode-specific cURL file first (curl_zepto_<pincode>.txt).
    Fall back to the generic curl_zepto.txt if that doesn't exist yet.
    See the module docstring above for why Zepto needs this, unlike Blinkit.
    """
    if pincode in _config_cache:
        return _config_cache[pincode]

    specific_path = os.path.join(_CURLS_DIR, f"curl_zepto_{pincode}.txt")
    generic_path = os.path.join(_CURLS_DIR, "curl_zepto.txt")

    path_to_use = specific_path if os.path.exists(specific_path) else generic_path

    try:
        config = load_curl_config(path_to_use)
    except ValueError as e:
        raise SystemExit(
            f"\n Couldn't load a real cURL from:\n   {path_to_use}\n\n"
            f" Reason: {e}\n\n"
            f" Fix: open that file, delete the placeholder instructions, and paste\n"
            f" your real 'Copy as cURL' text from Chrome's Network tab instead.\n"
            f" See curls/README.txt for the full steps.\n"
        )

    _config_cache[pincode] = config
    return config


def _extract_param_from_url(url, key):
    """
    Kept for consistency with extract_blinkit.py's helper, though Zepto's
    confirmed structure doesn't need it — store_id/product_id are direct
    fields here, not hidden inside a URL like Blinkit's merchant_id was.
    """
    if not url:
        return None
    match = re.search(rf"{key}=([^&]+)", url)
    return match.group(1) if match else None


def fetch_product(search_term, pincode):
    """
    Ask Zepto for ONE search term at ONE pincode.
    Returns the raw JSON (a Python dict) or None if the request failed.
    """
    config = _load_config_for_pincode(pincode)

    # Copy the captured body — don't mutate the cached shared config —
    # then override just the search text for this specific product.
    payload = dict(config["body"]) if isinstance(config["body"], dict) else {}
    if "query" in payload:
        payload["query"] = search_term
    else:
        payload["query"] = search_term  # ensure it's always present

    try:
        response = do_request(
            config["method"],
            config["url"],
            headers=config["headers"],
            json=payload,
            timeout=10,
        )

        print("Status:", response.status_code)

        if response.status_code != 200:
            print("=" * 80)
            print("Status Code:", response.status_code)
            print("Response Headers:")
            print(response.headers)
            print()
            print("Response Body:")
            print(response.text)
            print("=" * 80)
            return None

        return response.json()

    except Exception as e:
        print(e)
        return None


def parse_response(raw_json, search_term, pincode, platform, run_timestamp):
    """
    Dig the fields we care about out of the messy JSON.
    Returns a list of clean row-dictionaries.
    """
    rows = []
    if not raw_json:
        return rows

    layout = raw_json.get("layout", [])

    for widget in layout:
        resolver = widget.get("data", {}).get("resolver", {})
        data = resolver.get("data", {})
        items = data.get("items", [])

        if not items:
            continue

        for item in items:
            product_response = item.get("productResponse", {})
            if not product_response:
                continue

            product = product_response.get("product", {})
            variant = product_response.get("productVariant", {})

            # Money values arrive in PAISE (1/100th of a rupee) — divide
            # by 100 to get real rupee amounts.
            mrp = product_response.get("mrp", 0) / 100
            selling_price = product_response.get("sellingPrice", 0) / 100
            discounted_price = product_response.get("discountedSellingPrice", 0) / 100
            available_qty = product_response.get("availableQuantity", 0)

            rows.append({
                "timestamp":     run_timestamp,
                "platform":      platform,
                "pincode":       pincode,
                "search_term":   search_term,

                "product_id":        product.get("id"),
                "variant_id":        variant.get("id"),
                "name":              product.get("name", ""),
                "brand":             product.get("brand", ""),
                "pack_size":         variant.get("formattedPacksize", ""),
                "mrp":               mrp,
                "selling_price":     selling_price,
                "discounted_price":  discounted_price,
                "discount_percent":  product_response.get("discountPercent", 0),
                "available_quantity": available_qty,
                "in_stock":          available_qty > 0,
                "rating":            variant.get("ratingSummary", {}).get("averageRating"),
                "ratings":           variant.get("ratingSummary", {}).get("totalRatings"),
                "store_id":          product_response.get("storeId"),
            })

    return rows


def collect(basket, pincodes, platform, run_timestamp=None):
    """
    Loop over every product x every pincode, fetch + parse, collect all rows.
    Identical structure to extract_blinkit.py's collect().
    """
    if run_timestamp is None:
        run_timestamp = datetime.now().isoformat(timespec="minutes")

    all_rows = []
    for pincode in pincodes:
        print(f"[{platform}] pincode {pincode} ...")
        for term in basket:
            raw = fetch_product(term, pincode)
            all_rows.extend(parse_response(raw, term, pincode, platform, run_timestamp))
            time.sleep(1)          # <-- politeness / anti-block delay
    return all_rows


# =====================================================================
# QUICK TEST MODE — run this file directly to test ONE call
# =====================================================================
if __name__ == "__main__":
    print("Running a single test call for 'milk' ...")

    result = fetch_product("milk", "110075")

    if result is None:
        print("No response received.")
    else:
        out_path = "test_response_zepto_full.json"
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"Full response saved to {out_path}\n")

        rows = parse_response(
            result,
            search_term="milk",
            pincode="110075",
            platform="zepto",
            run_timestamp=datetime.now().isoformat(timespec="minutes"),
        )
        print(f"Parsed Products ({len(rows)} found):\n")

        for row in rows:
            print("=" * 50)
            print(f"Platform          : {row['platform']}")
            print(f"Pincode           : {row['pincode']}")
            print(f"Search term       : {row['search_term']}")
            print(f"Product ID        : {row['product_id']}")
            print(f"Name              : {row['name']}")
            print(f"Brand             : {row['brand']}")
            print(f"Selling Price     : \u20b9{row['selling_price']}")
            print(f"MRP               : \u20b9{row['mrp']}")
            print(f"In Stock          : {row['in_stock']}")
