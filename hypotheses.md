# Quick-Commerce Competitive Intelligence Engine
## Business Question & Hypotheses

**Author:** Shitij
**Date started:** 9 July 2026

---

## Primary Business Question

Which quick-commerce platform (Blinkit vs Zepto vs Instamart) is genuinely the
best value for an average Indian household — and is "cheapest" even a fixed
answer, or does it secretly shift depending on the **product**, the **pincode**,
and the **time of day**?

## Sub-Questions

1. **Price** — Who is actually cheapest, per category?
2. **Discounts** — Who slashes prices hardest, and on what?
3. **Availability** — Who runs out of stock most, and when?
4. **Geography** — Does the same product cost more in a richer pincode?
5. **Time** — Do prices quietly climb at night?
6. **Private labels** — Is each platform pushing its own in-house brands?

---

## Hypotheses (my bets BEFORE seeing the data)

Each is marked as: ✅ Confirmed / ❌ Killed / 🟡 Partially true / ⚪ Out of scope

- [x] **H1** — ❌ Killed. Zepto discounts hardest on impulse categories (snacks, cold
  drinks, ice cream) but is less competitive on staples (atta, rice).
  *Reasoning: impulse buys drive cart frequency and size.*
  *Result: the opposite held — staples were discounted roughly 2x harder than impulse items, on both platforms. See README.*

- [x] **H2** — ❌ Killed. Blinkit charges a premium for the SAME product in affluent
  pincodes vs middle-class ones (geographic price discrimination).
  *Reasoning: richer areas are less price-sensitive.*
  *Result: no meaningful price difference across pincode tiers once the comparison was restricted to products sold in all 3 pincodes. See README.*

- [x] **H3** — ⚪ Out of scope. Prices on cravings (ice cream, cold beverages) rise at night
  (9pm) vs morning.
  *Reasoning: late-night demand is inelastic — perfect for dynamic pricing.*
  *Status: deliberately not tested in this iteration — would require night-window collection runs that weren't part of this project's scope. Left here for transparency rather than dropped silently.*

- [x] **H4** — ✅ Confirmed. Each platform's private-label products are priced 15–25% below
  comparable national brands, pushed hardest in high-margin categories.
  *Reasoning: private labels are a margin play.*
  *Result: Blinkit discounts private label 42.2% vs 16.4% national; Zepto 31.9% vs 18.4%. See README.*

<!-- Optional 5th bet you can add:
- [ ] **H5** — Stockouts spike at night, and the fastest-delivery platform has
  the most stockouts because inventory turns faster.
-->
