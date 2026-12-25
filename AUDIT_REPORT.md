# DCF Studio: audit, repairs and test report

Scope: `app.py`, `dcf_core.py`, `dcf_charts.py`, `dcf_ui.py`, `requirements.txt`, `README.md` as uploaded on 24 Dec 2026.
Not verified: live Yahoo Finance, live Alpha Vantage, the real Streamlit Cloud deployment, visual rendering in a browser.
My sandbox cannot reach those services, so every external call was tested against mocked responses only.

## 1. Architecture as found

Search (`load_nse_list`) → `fetch_company` (one big function: Yahoo `.info`, statements, price, ratios, shares) → `suggest_assumptions`
(also fetches news) → sidebar widgets → `DCFInputs` → `value` / `apply_scenario` / `sensitivity` → charts and tabs → `export_excel`.
Streamlit caches `company()` for 1 hour and `nse_list()` for 24 hours.

## 2. Confirmed bugs

| # | Severity | Finding | Root cause | Status |
|---|---|---|---|---|
| 1 | High | "Share price must be above zero" appeared intermittently | Price came only from Yahoo `.info`, which fails often on shared cloud IPs. The backup `fast_info.get("last_price")` always returned `None` (yfinance only recognises `lastPrice`). | Fixed |
| 2 | High | A failed fetch stayed broken for an hour | `st.cache_data` stored the incomplete result (price 0 or None) for 3600 s. Same for the NSE list fallback (24 h) and empty news (30 min). | Fixed: incomplete results are never cached (`PartialResult`), 60–90 s per-session throttle |
| 3 | High | After Yahoo recovered, CMP could stay at 0 | Widgets used fixed keys (`{symbol}_px`). Streamlit ignores a new `value=` once a key has state. | Fixed: keys include the data-driven default. Regression test included |
| 4 | High | One missing input blocked the whole DCF | `st.stop()` when price ≤ 0, although the engine never uses price | Fixed: price is optional; revenue and shares still block |
| 5 | High | Bank warning missing for some banks | Detection was `"financial" in sector`, and `sector` comes from the same `.info` call that fails | Fixed: industry, name, symbol list; separate wording for bank / NBFC / insurer / other |
| 6 | High | Demerger logic gave arbitrary results | Any headline containing "merger" set `is_demerger`, which forced growth to 5%, margin ≥ 10%, capex ≤ 6% and claimed "news confirms a demerger" | Fixed: headlines are evidence only; no forced margin/capex; placeholders labelled |
| 7 | Medium | Anomaly check unreliable | Needed ≥ 3 rows; CAGR used row count as years; a missing year looked like a decline; trailing-quarter drops ignored | Fixed: consecutive years only, real span, TTM check, values shown |
| 8 | Medium | Alerts hidden in "Why this price" tab | Notes were rendered only in that tab | Fixed: alerts at the top, de-duplicated |
| 9 | Medium | Missing data silently became 0 | Capex missing → FCF yield overstated; debt/cash missing → net debt 0; EV ratios with missing debt/cash | Fixed or disclosed (data checks) |
| 10 | Medium | Repeated network calls on every rerun | `suggest_assumptions` called `fetch_news` (twice) on each interaction | Fixed: core-level 30 min cache, failures not cached |
| 11 | Medium | Silent assumption overrides | margin < 1% → 5%, growth < −5% → 2%, WACC clipped to 5–25%, beta 1.0 default, none disclosed | Now disclosed in notes / sidebar text |
| 12 | Low | Donut chart with negative terminal value | Pie of a negative number is meaningless | Guarded |
| 13 | Low | TTM revenue summed any four quarters | Missing quarter would give a wrong TTM | Quarters must be consecutive |
| 14 | Low | Overclaiming text | "ensure 100% accuracy" in the footer | Reworded |
| 15 | Low | Two identical app files | `app.py` and `streamlit_app_py.py` | Keep one (not changed here) |

Verified correct (by independent hand calculation in tests): FCFF, discounting, terminal value, EV-to-equity bridge,
per-share value, Bear/Base/Bull, sensitivity grid, waterfall reconciliation, WACC formula, NaN handling when WACC ≤ g.

## 3. Root causes asked for

1. **Intermittent share price:** bugs 1, 2 and 3 together. Yahoo's profile call fails intermittently on cloud IPs, the backup was broken, and the failure was then cached and also pinned in the widget. I could not reproduce the live Yahoo failure from my sandbox. This is inferred from the code and yfinance source.
2. **Missing bank warnings:** bug 5 (sector-only detection through a call that fails).
3. **Missing anomaly/demerger warnings:** with the profile missing the company name fell back to the symbol (so news searches for "TMPV" found little), the anomaly needed three annual rows and a keyword match, and the output sat in a tab. Whether Yahoo restated TMPV's history (which would hide the fall) is unverified.

## 4. Free data sources evaluated

| Source | Free? | Used? | Notes |
|---|---|---|---|
| Yahoo Finance via `yfinance` | Yes, no key | Primary | Unofficial; rate limits on shared IPs |
| Yahoo chart API, direct | Yes, no key | 2nd step | Same company's data, so not independent of a Yahoo outage |
| Alpha Vantage, BSE listing | Yes, key, 25 requests/day | 3rd step, optional | One third-party page lists BSE as supported; another reports NSE/BSE returning empty fundamentals. Price coverage per ticker **not verified live** |
| Tapetide | Free tier (50 calls/day, per the vendor's own comparison) | No | Response format and terms not verified |
| Financial Modeling Prep | Free tier exists | No | Indian coverage on the free tier not verified |
| NSE website API, Screener, `finfetch` | No official API | No | Unofficial scraping of sites whose terms may forbid it, and often blocked from cloud IPs |
| Google Finance | No API | No | |

**Feature with no reliable free fallback: financial statements, share count and company profile.** Why: no free source with a documented API and verified NSE coverage was found. Remaining: price, DCF, charts, Excel; share count has statement-based fallbacks. Manual input: yes (starting revenue, shares, net debt, CMP).

## 5. Tests

`pytest`: **111 passed** (market-data providers and validation, classification, anomalies, fetch flow, DCF engine against independent calculations, charts, Excel, and the full Streamlit script through `AppTest`).
Mutation check: deliberately breaking FCFF sign, the equity bridge and the anomaly threshold made tests fail each time.
Not tested: live APIs, real deployment, pixel-level appearance (CSS and layout files are untouched; the UI diff is 22 lines handling a missing price plus two footer sentences).
Tested with: streamlit 1.68, yfinance 1.8.0, pandas 3.0.6, numpy 2.5.4, plotly 7.2.0, openpyxl 3.1.5, requests 2.34.2.

## 6. Remaining limitations

- Yahoo outages still remove sector, market cap and analyst data; the app says so and falls back to names/symbols.
- When Yahoo is fully unreachable, one page load can take roughly 10–20 seconds because of retries; later reruns are throttled.
- Alpha Vantage is an optional, unverified-coverage fallback with a 25/day cap.
- Name-based bank/NBFC detection and the symbol list are not exhaustive.
- Working capital and lease debt simplifications, year-end discounting, 5% default terminal growth, Excel without formulas.

## 7. Deployment

1. Replace the repo files with the delivered ones (delete `streamlit_app_py.py`). `requirements.txt` is unchanged.
2. Optional: add `ALPHA_VANTAGE_API_KEY` under App → Settings → Secrets.
3. Commit to `main`; Streamlit Cloud redeploys. Then press **Reboot app**.
4. Smoke test: a normal company, a bank (e.g. HDFC Bank), and temporarily unplug the price (enter 0 in CMP) to see the unavailable state.
I have not deployed or tested this on Streamlit Cloud.

## 8. Change log

| File | Change |
|---|---|
| `market_data.py` (new) | Provider chain, quote validation, retry with backoff, secrets handling |
| `dcf_validation.py` (new) | Classification, anomaly detection, headline evidence, data checks |
| `dcf_core.py` | Split fetch into fundamentals + price, ratio refactor, share fallbacks, new assumption logic, news cache, price-optional functions |
| `app.py` | Cache policies, widget keys, optional price, alert area, CAPM guard |
| `dcf_ui.py`, `dcf_charts.py` | Handle missing price; footer wording |
| `tests/`, `pytest.ini`, `requirements-dev.txt` | New test suite |
| `.streamlit/secrets.toml.example`, `.gitignore` | Secrets handling |
| `README.md` | Providers, configuration, testing, limitations |

## 9. Final deployment-readiness review (24 Dec 2026)

Done in a fresh virtual environment built only from the delivered `requirements.txt` (resolved today to streamlit 1.69.0,
yfinance 1.9.0, pandas 3.1.2, numpy 2.5.5, plotly 7.3.0, requests 2.34.2, openpyxl 3.1.5; Python 3.12.3).
Fixes made during this review: debt-only/cash-only/EBIT/D&A/capex-missing warnings moved to the top of the page; a stale-share-count
warning when shares come from the annual balance sheet; `components.html` guarded because Streamlit has deprecated it; fewer stacked retries
when Yahoo is already failing; one unused import removed. Five new tests added (111 total).
