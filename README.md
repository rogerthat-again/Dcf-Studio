
# DCF Studio

### An Interactive Discounted Cash Flow Valuation Dashboard

A Python-based financial valuation application built with **Streamlit**, designed to estimate the intrinsic value of listed companies using the **Discounted Cash Flow (DCF) methodology**.

DCF Studio combines financial data, customisable assumptions, scenario analysis and interactive visualisations into one dashboard.

---

## 🚀 Features

### 1. Company Search & Financial Data

- Search companies by name or NSE symbol.
- Fetch financial information using Yahoo Finance (`yfinance`).
- Retrieve historical financial statements and selected market data.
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

The application also includes model sanity checks and data warnings.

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
| Plotly | Interactive visualisations |
| OpenPyXL | Excel export |

---

## 📁 Project Structure

```text
DCF-Studio/
│
├── app.py              # Main Streamlit application
├── dcf_core.py         # DCF calculations and financial data
├── dcf_charts.py       # Charts and visualisations
├── dcf_ui.py           # Interface and styling
├── requirements.txt    # Project dependencies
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

The application will open in your browser.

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
Equity\ Value = EV - Net\ Debt - Minority\ Interest
$$

### Intrinsic Value Per Share

$$
Intrinsic\ Value = \frac{Equity\ Value}{Shares\ Outstanding}
$$

The model uses a five-year explicit forecast period followed by a terminal value calculation.

---

## ⚠️ Limitations & Disclaimer

- Financial data is sourced from external providers and may be incomplete, delayed or inconsistent.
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
