============================================================
WHAT THIS FOLDER IS FOR
============================================================
These .txt files hold your raw "Copy as cURL" captures from Chrome's
Network tab. curl_parser.py reads them at runtime and extracts the
endpoint, headers, cookies, and fixed request parameters automatically
— so when a session token expires, you fix it by replacing a TEXT FILE,
not by editing Python code.

FILES:
  curl_blinkit.txt          Blinkit's capture. One file covers all
                             pincodes, since Blinkit takes pincode as a
                             simple parameter you can swap per request.

  curl_zepto.txt             Zepto's GENERIC/fallback capture. Used for
                             any pincode without its own dedicated file.

  curl_zepto_<pincode>.txt   OPTIONAL per-pincode Zepto captures.
                             Zepto ties your location to header values
                             (store_id, store_ids, store_etas) that get
                             baked in at capture time — so switching
                             pincodes properly needs a FRESH capture per
                             pincode, not just a swapped variable.
                             Example: curl_zepto_110075.txt for Dwarka.
                             If this file doesn't exist for a given
                             pincode, curl_zepto.txt is used instead.

WHEN A TOKEN EXPIRES:
  1. Redo the Network tab capture in Chrome (same steps as before).
  2. Paste the fresh cURL over the OLD contents of the relevant file.
  3. Save. Rerun your script. That's it — no Python changes needed.
============================================================
