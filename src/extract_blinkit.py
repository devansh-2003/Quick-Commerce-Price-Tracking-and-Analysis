"""
extract_blinkit.py  —  Quick-Commerce data extraction  (Blinkit ONLY)
=======================================================================
This file knows how to talk to BLINKIT, and only Blinkit. Zepto has its
own file, extract_zepto.py, with its own endpoint/headers/parsing.

Both files expose the SAME function names (fetch_product, parse_response,
collect) so run_collection.py can call either one interchangeably, by name.

>>> NEW: headers/cookies now load from a saved cURL file, not hardcoded <<<
Instead of hand-editing a HEADERS dict every time your session token
expires, this file loads its endpoint, headers, and fixed query params
from curls/curl_blinkit.txt at startup (see curl_parser.py). When your
token expires:
  1. Re-copy the request in Chrome: Network tab -> right-click -> Copy
     as cURL.
  2. Paste it into curls/curl_blinkit.txt, replacing the old contents.
  3. Rerun the script. No Python editing required.

Only the SEARCH-TERM-related keys (actual_query / q) get overridden per
product — everything else captured in the cURL (offset, limit, auth,
location headers, etc.) is reused exactly as saved.

>>> FULLY CONFIRMED response shape — nothing left to guess <<<
  Response:  raw_json["response"]["snippets"]  -> list of products
             snippet["data"]                   -> identity, name, image
             snippet["data"]["atc_action"]["add_to_cart"]["cart_item"]
                     -> price, mrp, brand, inventory
             snippet["data"]["product_state"]  -> e.g. "out_of_stock"

>>> ONE THING STILL WORTH DOUBLE-CHECKING <<<
  Your saved cURL's query params likely include "offset": 12. That
  usually means "skip the first 12 results". Testing has shown many
  searches never return the exact brand searched for — try capturing
  a fresh cURL with offset reset to 0 in the browser and compare.
"""

import json
import os
import re                 # lets us pull a value out of a URL string (see merchant_id below)
import time                # lets us pause between requests (be polite to servers)
from datetime import datetime

from curl_parser import load_curl_config
from http_client import do_request, using_curl_cffi   # browser-impersonating client


# =====================================================================
# Load endpoint, headers, and fixed query params from the saved cURL.
#
# WHY THIS IS LAZY (loaded on first actual USE, not at import time):
# run_collection.py imports both extract_blinkit.py and extract_zepto.py
# up front, regardless of which platforms are currently active. If this
# file tried to load its cURL immediately on import, then having ONLY
# Blinkit set up (with Zepto's file still a placeholder) would crash the
# whole program just from importing run_collection.py — even if Zepto
# was never going to be used this run. Loading lazily means this file
# only complains if YOU actually try to fetch Blinkit data without a
# valid cURL saved — not just for existing in the same project.
# =====================================================================
_HERE = os.path.dirname(os.path.abspath(__file__))
_CURL_FILE = os.path.join(_HERE, "curls", "curl_blinkit.txt")

_config = None  # populated on first call to _ensure_config_loaded()


def _ensure_config_loaded():
    global _config, ENDPOINT_URL, HTTP_METHOD, HEADERS, _BASE_QUERY_PARAMS
    if _config is not None:
        return

    try:
        _config = load_curl_config(_CURL_FILE)
    except ValueError as e:
        raise SystemExit(
            f"\n Couldn't load a real cURL from:\n   {_CURL_FILE}\n\n"
            f" Reason: {e}\n\n"
            f" Fix: open that file, delete the placeholder instructions, and paste\n"
            f" your real 'Copy as cURL' text from Chrome's Network tab instead.\n"
            f" See curls/README.txt for the full steps.\n"
        )

    ENDPOINT_URL = _config["url"]
    HTTP_METHOD = _config["method"]
    HEADERS = _config["headers"]              # cookies are already folded in here
    _BASE_QUERY_PARAMS = _config["query_params"]

    # DIAGNOSTIC — prints what was actually parsed, so you can sanity-check
    # it against what you expect BEFORE any request is even sent. If this
    # looks wrong (wrong URL, missing headers, wrong method), the bug is
    # in the cURL capture/paste, not in the request-sending code below.
    print("=" * 60)
    print("Loaded cURL config for Blinkit:")
    print(f"  HTTP client: {'curl_cffi (browser impersonation)' if using_curl_cffi() else 'plain requests (NOT installed - will likely be blocked)'}")
    print(f"  Method:      {HTTP_METHOD}")
    print(f"  URL:         {ENDPOINT_URL}")
    print(f"  Headers:     {len(HEADERS)} found -> {list(HEADERS.keys())}")
    print(f"  Query params: {len(_BASE_QUERY_PARAMS)} found -> {list(_BASE_QUERY_PARAMS.keys())}")
    print(f"  Search-term keys present: {[k for k in _SEARCH_TERM_KEYS if k in _BASE_QUERY_PARAMS]}")
    print("=" * 60)


# Placeholders so these names exist even before first use (e.g. for
# anything that inspects them before a real fetch happens).
ENDPOINT_URL = None
HTTP_METHOD = None
HEADERS = None
_BASE_QUERY_PARAMS = None

# Which keys in the captured query string actually hold the search text —
# Blinkit's real request used BOTH of these for the same search term.
_SEARCH_TERM_KEYS = ["actual_query", "q"]


def _extract_param_from_url(url, key):
    """
    Small helper: some values (like merchant_id) don't sit in their own
    clean field — they're hidden INSIDE another field's text, like a URL:

        "grofers://pdp?product_id=176&merchant_id=42997&..."

    This function digs a specific key=value pair out of a URL-shaped
    string using a regex (a pattern-matching tool). Returns None if the
    key isn't found, so it never crashes if the URL is missing/different.
    """
    if not url:
        return None
    match = re.search(rf"{key}=([^&]+)", url)
    return match.group(1) if match else None


def fetch_product(search_term, pincode):
    """
    Ask Blinkit for ONE search term.

    The base query params (offset, limit, search_method, auth-adjacent
    fields, etc.) all come from your saved cURL file, untouched. Only the
    search-term keys get overridden here, per product, per call.
    """
    _ensure_config_loaded()   # loads on first real use, not at import time

    params = dict(_BASE_QUERY_PARAMS)     # copy — don't mutate the shared base
    for key in _SEARCH_TERM_KEYS:
        if key in params:
            params[key] = search_term

    try:
        response = do_request(
            HTTP_METHOD,
            ENDPOINT_URL,
            headers=HEADERS,
            params=params,
            timeout=10,
        )

        print("Status:", response.status_code)

        if response.status_code != 200:
            print(response.text[:500])
            return None

        return response.json()

    except Exception as e:
        print(e)
        return None


# =====================================================================
# FULLY CONFIRMED (from your real test call + manual JSON inspection):
#   raw_json["response"]["snippets"]              -> the list of products
#   snippet["data"]                                -> identity, name, image
#   snippet["data"]["atc_action"]["add_to_cart"]
#            ["cart_item"]["price" / "mrp" / "brand" / "inventory"]
#   snippet["data"]["product_state"]               -> e.g. "out_of_stock"
# Nothing left to guess here — every field below is a real, found path.
# =====================================================================
def parse_response(raw_json, search_term, pincode, platform, run_timestamp):
    """
    Dig the fields we care about out of the messy JSON.
    Returns a list of clean row-dictionaries.
    """
    rows = []
    if not raw_json:
        return rows

    snippets = raw_json.get("response", {}).get("snippets", [])

    for snippet in snippets:
        data = snippet.get("data", {})

        identity = data.get("identity", {})
        name_block = data.get("name", {})
        image_block = data.get("image", {})
        deeplink_url = (
            data.get("click_action", {})
                .get("blinkit_deeplink", {})
                .get("url", "")
        )

        # Price/mrp/brand/inventory all live one level deeper, tucked
        # inside the "add to cart" button's own data — a bit unusual,
        # but confirmed by manually inspecting the saved JSON file.
        cart_item = (
            data.get("atc_action", {})
                .get("add_to_cart", {})
                .get("cart_item", {})
        )

        # There's no simple True/False "in stock" field. Instead we
        # combine TWO signals: an explicit state string (which reads
        # "out_of_stock" when unavailable) AND the raw inventory count,
        # as a safety net in case either one is missing on its own.
        product_state = data.get("product_state")
        inventory = cart_item.get("inventory")
        in_stock = (product_state != "out_of_stock") and ((inventory or 0) > 0)

        rows.append({
            "timestamp":     run_timestamp,
            "platform":      platform,
            "pincode":       pincode,
            "search_term":   search_term,

            "product_id":    identity.get("id"),
            "name":          name_block.get("text"),
            "image_url":     image_block.get("url"),
            "merchant_id":   _extract_param_from_url(deeplink_url, "merchant_id"),

            "brand":         cart_item.get("brand"),
            "price":         cart_item.get("price"),
            "mrp":           cart_item.get("mrp"),
            "inventory":     inventory,
            "product_state": product_state,
            "in_stock":      in_stock,
        })
    return rows


def collect(basket, pincodes, platform, run_timestamp=None):
    """
    Loop over every product x every pincode, fetch + parse, collect all rows.
    A polite 1-second pause between requests keeps us under the radar and
    kind to their servers.

    WHY run_timestamp is captured ONCE, outside the loop:
    Collecting 120 products can take a couple of minutes. If every row
    stamped itself with datetime.now() individually, product #1 might
    read "09:00:03" and product #120 might read "09:02:47" — technically
    true, but it muddies later analysis like "what was the 9am snapshot?"
    Stamping the WHOLE batch with one shared timestamp keeps every row
    from this run cleanly grouped together as "the 9am run" for Day 5's
    time-series work.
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
    result = fetch_product("milk", "110017")

    if result is None:
        print("\nNo response — check curls/curl_blinkit.txt has a fresh, valid cURL.")
    else:
        print("\nSuccess! Here is a short preview (first 1000 characters):\n")
        print(json.dumps(result, indent=2)[:1000])

        out_path = "test_response_full.json"
        with open(out_path, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\n--- Full response saved to {out_path} ---")
