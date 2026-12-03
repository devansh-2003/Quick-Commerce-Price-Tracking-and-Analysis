

Live price tracking and analysis across India's quick-commerce dark-store platforms — **Blinkit** and **Zepto** — testing pricing hypotheses with real, scraped data rather than assumptions.

> 📊 **Full analysis notebook (code + output):** [Open in Google Colab]https://colab.research.google.com/drive/1-qphDDiy5IDWsieMUfaYtvd04VilZU6D?usp=sharing

---

## What This Project Does

Collects live product prices across a fixed 121-item grocery basket, across 3 Delhi pincodes (rich / middle-class / competitive), and tests a set of pre-registered hypotheses about how quick-commerce platforms price:

- Who discounts harder — everyday staples or impulse buys?
- Do platforms charge more in richer neighborhoods?
- Do platforms discount their own private-label products more aggressively than national brands?
- Who's actually cheaper overall, Blinkit or Zepto?

Hypotheses were written down **before** looking at the data, then tested and honestly marked as confirmed or killed — not reshaped to fit the results.

## Tech Stack

Python · pandas · numpy · matplotlib · `curl_cffi` (browser-impersonating requests) · cron / Task Scheduler

## Methodology

1. **Collection** — scraped live prices for the full basket across all pincodes, saved as timestamped snapshots.
2. **Cleaning** — removed empty/failed scrape rows, de-duplicated per platform's own data structure, and unified Blinkit's and Zepto's differently-named price fields into one `unified_price` column.
3. **Enrichment** — merged in product category, impulse-buy flag, and pincode tier (affluent/middle/competitive).
4. **Fair comparison** — before comparing prices across pincodes, filtered down to only products actually sold in **all three** pincodes, so the comparison isn't skewed by different product mixes per area.
5. **Hypothesis testing** — each hypothesis checked on the combined data, then re-checked separately per platform to make sure the pattern wasn't just one platform dragging the average.

---

## Key Findings

### H1 — Do impulse items get discounted harder than staples?
**Killed — the opposite is true.** Staples (atta, rice, dal) are discounted roughly **twice as hard** as impulse buys (chips, ice cream, soda), on both platforms independently. Likely reason: staples are commodity items people price-compare across apps, forcing harder competition on price.

![Staples vs Impulse discount comparison](charts/chart1_h1_impulse_vs_staples.png)

### H2 — Do richer pincodes get charged more for the same product?
**Killed.** Once the comparison was restricted to products actually available in all 3 pincodes, average prices came out nearly identical across affluent, middle-class, and competitive areas — on both platforms. No evidence of geographic price discrimination in this basket.

![Price by pincode tier](charts/chart2_h2_geographic.png)

### H4 — Do platforms discount their own private-label brand more than national brands?
**Confirmed, and stress-tested.** To keep the comparison fair, private-label products (mostly in the Staples category) were compared only against other Staples products — not the whole basket. The pattern held:

| Platform | National brands (avg. discount) | Private label (avg. discount) |
|---|---|---|
| Blinkit | 16.4% | **42.2%** |
| Zepto | 18.4% | **31.9%** |

Both platforms lean on aggressive private-label discounting, Blinkit more so than Zepto.

![Private label vs national brand discount](charts/chart3_h4_private_label.png)

### Who's cheaper overall?
Comparing average prices for every product available on both platforms in the same pincode: **Blinkit was cheaper in 55.3% of cases, Zepto in 44.7%.** A modest edge, not a landslide.

![Overall win rate between platforms](charts/chart4_overall_winner.png)

---

## Project Structure

```
config/          product basket + pincode list
src/             scraping + collection scripts
data/raw/        timestamped raw pulls
data/processed/  cleaned, merged, analysis-ready data
charts/          exported chart images (this README)
scheduler/       cron / Task Scheduler setup for automated collection
```

*(Full cleaning + analysis code lives in the linked Colab notebook above — this repo focuses on the scraping pipeline and results.)*
