# DCF Studio

### An Interactive Discounted Cash Flow Valuation Dashboard

A Python-based financial valuation application built with **Streamlit**, designed to estimate the intrinsic value of listed companies using the **Discounted Cash Flow (DCF) methodology**.

DCF Studio combines financial data, customisable assumptions, scenario analysis and interactive visualisations into one dashboard.

---

## 🚀 Features

### 1. Company Search & Financial Data

- Search companies by name or NSE symbol.
- Fetch financial statements and company data from Yahoo Finance (`yfinance`).
- Fetch the share price through a validated fallback chain (Yahoo, Yahoo chart API, optional Alpha Vantage BSE). A price is shown only if it is numeric, above zero, for the right company and exchange, and not stale. Its source and date are displayed.
- The DCF value does **not** depend on the live price. If no price can be found, the valuation still works and the market comparison is shown as unavailable.
- Use automatically suggested assumptions as starting points.

### 2. DCF Valuation Model

- Five-year financial projections.
- Free Cash Flow to Firm (FCFF) calculations.
- WACC-based discounting of projected cash flows.
- Terminal value using the Gordon Growth Model.
- Enterprise value to equity value bridge.
- Estimated intrinsic value per share.

### 3. Scenario Analysis

Compare three valuation scenarios:

| Scenario | Purpose |
|:---|:---|
| **Bear Case** | Conservative assumptions |
| **Base Case** | Central assumptions |
| **Bull Case** | Optimistic assumptions |

Adjust revenue growth, operating margins, WACC and terminal growth to examine their impact on estimated value.

### 4. WACC & CAPM

Build a WACC estimate using:

- Risk-free rate
- Equity beta
- Equity risk premium
- Cost of debt
- Tax rate

Users can also enter WACC manually.

### 5. Sensitivity Analysis & Visualisation

- WACC versus terminal growth sensitivity matrix.
- Historical versus projected financial performance.
- Scenario valuation comparisons.
- Enterprise value waterfall.
- Terminal value contribution analysis.

### 6. Financial Ratios & Model Checks

Selected financial metrics include:

- Return on Equity (ROE)
- Return on Capital Employed (ROCE)
- Operating and net profit margins
- Debt-to-equity ratio
- Current ratio
- P/E and P/B ratios, where available

The application also includes model sanity checks and data warnings:

- Bank, NBFC, insurer and other financial-company detection (Yahoo industry, company name and a symbol list), with wording suited to each.
- Revenue-anomaly detection: a fall of more than 20% between consecutive fiscal years, or between the last fiscal year and the trailing four quarters. The years and values are shown. Headlines are used only as supporting evidence of a demerger, never as proof.
- Missing-data checks that distinguish missing values from genuine zeros.

### 7. Excel Export

Export valuation scenarios and supporting model outputs into an Excel workbook for further analysis.

---

## 🛠️ Technology Stack

| Technology | Application |
|:---|:---|
| Python | Core programming |
| Streamlit | Interactive dashboard |
| Pandas | Data processing |
| NumPy | Numerical calculations |
| yfinance | Financial and market data |
| requests | Direct Yahoo chart API and optional Alpha Vantage calls |
| pytest | Automated tests (development only) |
| Plotly | Interactive visualisations |
| OpenPyXL | Excel export |

---

## 📁 Project Structure

```text
DCF-Studio/
│
├── app.py              # Main Streamlit application
├── dcf_core.py         # DCF calculations and financial data
├── market_data.py      # Share-price providers, validation, retries
├── dcf_validation.py   # Company classification, revenue anomalies, data checks
├── dcf_charts.py       # Charts and visualisations
├── dcf_ui.py           # Interface and styling
├── tests/              # pytest suite (mocked data, no live APIs)
├── .streamlit/
│   ├── config.toml           # Theme colours (keeps the dark navy look on newer Streamlit)
│   └── secrets.toml.example  # Template for the optional API key
├── requirements.txt    # Runtime dependencies
├── requirements-dev.txt# Adds pytest
├── pytest.ini          # Test settings
├── AUDIT_REPORT.md     # Technical audit and test report
└── README.md
```

---

## ⚙️ Installation & Setup

### Step 1 — Clone the Repository

```bash
git clone https://github.com/rogerthat-again/Dcf-Studio.git
cd Dcf-Studio
```

### Step 2 — Create a Virtual Environment

```bash
python -m venv venv
```

**Activate the environment:**

**Windows**
```bash
venv\Scripts\activate
```

**macOS / Linux**
```bash
source venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Launch DCF Studio

```bash
streamlit run app.py
```

If your terminal says `streamlit` is not recognised (common on Windows), use:

```bash
python -m streamlit run app.py
```

The application will open in your browser. Run the command from the folder that contains `app.py`, so that Streamlit also picks up `.streamlit/config.toml`. That file sets the theme colours; without it, newer Streamlit versions show their own default dark colours in some boxes.

### Optional: free Alpha Vantage key (price fallback)

Yahoo Finance needs no key. If you want a second, independent price source:

1. Get a free key at <https://www.alphavantage.co/support/#api-key> (no card; free tier is 25 requests per day).
2. Locally, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste the key. That file is git-ignored.
3. On Streamlit Community Cloud, open **App → Settings → Secrets** and add `ALPHA_VANTAGE_API_KEY = "your-key"`.

Never put the key in the source code or commit it. Without a key the app simply skips that provider.

### Run the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use mocked data only. They need no internet access and no API keys.

---

Tested with Python 3.12, Streamlit 1.69, yfinance 1.9 and pandas 3.1. Streamlit Community Cloud deployment was not part of the automated tests. See `AUDIT_REPORT.md` for the full test and audit notes.

---

## 📊 Valuation Methodology

DCF Studio follows an FCFF-based Discounted Cash Flow approach.

### Free Cash Flow to Firm (FCFF)

$$
FCFF = NOPAT + Depreciation - CapEx - \Delta NWC
$$

### Enterprise Value

$$
EV = PV(\text{Forecast FCFF}) + PV(\text{Terminal Value})
$$

### Terminal Value — Gordon Growth Model

$$
TV = \frac{FCFF_{n+1}}{WACC-g}
$$

### Equity Value

$$
Equity\ Value = EV - (Debt - Cash) - Minority\ Interest
$$

### Intrinsic Value Per Share

$$
Intrinsic\ Value = \frac{Equity\ Value}{Shares\ Outstanding}
$$

The model uses a five-year explicit forecast period followed by a terminal value calculation.

---

## ⚠️ Limitations & Disclaimer

- Financial data is sourced from external providers and may be incomplete, delayed or inconsistent. Statements, share counts and the company profile come only from Yahoo Finance. No reliable free alternative was found, so when Yahoo is unavailable the app asks for manual input instead of guessing.
- Share prices can come from Yahoo or, optionally, Alpha Vantage's BSE listing (free tier: 25 requests a day). The BSE price is matched to the NSE symbol by ticker only and is labelled as such. Whether Alpha Vantage covers every Indian ticker was not verified.
- Yahoo Finance has no official free API. Requests from shared cloud servers can be rate-limited, which is the main cause of missing data.
- Working capital is a simple assumption (a share of revenue growth), not read from the balance sheet. Debt as reported by Yahoo may include lease liabilities. Cash flows are discounted at year end, not mid-year.
- Demerger detection uses news headlines as supporting evidence only. It cannot confirm a demerger. Bank and NBFC detection uses Yahoo industry, the company name and a symbol list that is not exhaustive.
- The Excel export contains calculated values, not live formulas.
- Automatically generated assumptions are starting points, not verified analyst forecasts.
- Valuation results are sensitive to revenue growth, margins, WACC and terminal growth assumptions.
- A standard FCFF DCF is generally unsuitable for banks and many financial institutions.
- All financial inputs and outputs should be independently verified.

**DCF Studio is an independent educational and analytical project.** It does not provide investment advice, buy/sell recommendations or guaranteed estimates of intrinsic value.

---

## 👨‍💻 Author

**Shivam Sanjay Chintawar**

BBA (Finance) | BMCC, Pune

[GitHub Profile](https://github.com/rogerthat-again)

---

*Built to explore how financial assumptions translate into business valuation.*
