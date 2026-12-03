"""
run_collection.py  —  the thing your SCHEDULER runs 3x a day
=============================================================
This wires everything together: read the basket + pincodes, run the
extraction for each platform, and save ONE timestamped CSV per run.

Every run creates a file like:  data/raw/2026-07-09_0900.csv
So by Day 5 you'll have many snapshots = a time-series. That is the
fuel for dynamic-pricing detection. THIS is why we schedule it.

>>> WHY THIS FILE NO LONGER LOOPS OVER A PLAIN LIST OF PLATFORM NAMES <<<
The earlier version looped over ["blinkit", "zepto"] and called ONE
shared collect() function for both — but that shared function only
ever knew how to reach Blinkit. Every "zepto" row was silently just
Blinkit data wearing the wrong label — confirmed by checking merchant_id
and prices, which were identical under both labels.

Now each platform is its own module (extract_blinkit.py, extract_zepto.py),
each with its OWN collect() function that can only ever talk to its own
real endpoint. This makes that entire bug structurally impossible to
repeat — there is no longer a single function that could serve the
wrong platform's data by mistake.
"""

import os
from datetime import datetime

import pandas as pd

# Each platform is its own module, imported under its own name.
# extract_zepto currently only has PLACEHOLDER values until you do
# Zepto's Network tab hunt — see the ACTIVE_PLATFORMS list below.
import extract_blinkit
import extract_zepto


# ---- which platforms are actually ready to collect real data ----
# Add a platform here ONLY once its extract_<platform>.py file has a
# CONFIRMED, tested endpoint — not before, or you'll silently collect
# broken/placeholder data. Blinkit is confirmed; Zepto is not yet.
ACTIVE_PLATFORMS = {
    "blinkit": extract_blinkit,
     "zepto": extract_zepto,   # <-- uncomment once extract_zepto.py is confirmed working
}


# ---- where things live ----
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW_DIR = os.path.join(ROOT, "data", "raw")


def load_basket():
    df = pd.read_csv(os.path.join(ROOT, "config", "basket.csv"))
    return df["product_search_term"].dropna().tolist()


def load_pincodes():
    # comment='#' skips the explanatory note-lines at the bottom of the file
    df = pd.read_csv(os.path.join(ROOT, "config", "pincodes.csv"), comment="#")
    df = df.dropna(subset=["pincode"])
    # the "affluent_optional" row is a stand-by alternative, not part of the
    # default 3-pincode run — swap it in yourself by editing the tier if wanted
    df = df[df["tier"] != "affluent_optional"]
    return df["pincode"].astype(int).astype(str).tolist()


def main():
    basket = load_basket()
    pincodes = load_pincodes()

    # ONE timestamp for this whole run — every row collected in this batch
    # shares it, keeping "the 9am run" cleanly grouped for Day 5's
    # time-series work. See extract_blinkit.py's collect() for the full
    # reasoning.
    run_timestamp = datetime.now().isoformat(timespec="minutes")
    print(f"Starting collection run: {run_timestamp}")
    print(f"Active platforms this run: {list(ACTIVE_PLATFORMS.keys())}")

    all_rows = []
    for platform_name, platform_module in ACTIVE_PLATFORMS.items():
        # Each module's OWN collect() function — guaranteed to only ever
        # reach that platform's own real endpoint.
        all_rows.extend(
            platform_module.collect(basket, pincodes, platform_name, run_timestamp)
        )

    if not all_rows:
        print("No data collected this run — check the endpoint/headers.")
        return

    # save ONE file per run, stamped with date + time
    os.makedirs(RAW_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    out = os.path.join(RAW_DIR, f"{stamp}.csv")
    pd.DataFrame(all_rows).to_csv(out, index=False)
    print(f"Saved {len(all_rows)} rows -> {out}")


if __name__ == "__main__":
    main()
