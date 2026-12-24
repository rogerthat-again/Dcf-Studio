DCF Studio

An interactive DCF valuation dashboard for NSE-listed companies.

DCF Studio is a Python-based financial valuation application built with Streamlit. It allows users to explore the intrinsic value of Indian listed companies using a Discounted Cash Flow (DCF) model based on Free Cash Flow to the Firm (FCFF).

The application combines company financial data, customisable valuation assumptions, scenario analysis and visualisations to help users understand how different business and financial assumptions affect estimated intrinsic value.

Features

1. Company Search & Financial Data

- Search companies by name or NSE symbol.
- Fetch company financial information using Yahoo Finance ("yfinance").
- Retrieve historical financial statements and selected market data.
- Automatically suggest starting assumptions based on available historical financials.
- Manually edit company inputs where required.

2. DCF Valuation Model

- Five-year revenue and cash flow projections.
- FCFF-based valuation methodology.
- NOPAT, depreciation, capital expenditure and working capital calculations.
- Discounting of projected cash flows using WACC.
- Terminal value calculation using the Gordon Growth Model.
- Enterprise value to equity value bridge.
- Intrinsic value per share estimation.

3. Bear, Base & Bull Scenarios

Explore three valuation cases by adjusting key assumptions, including:

- Revenue growth
- Operating profit margin
- WACC
- Terminal growth rate

Compare estimated fair value per share across scenarios and against the current market price.

4. WACC & CAPM

Users can either enter WACC manually or build an estimate using CAPM-related inputs:

- Risk-free rate
- Equity beta
- Equity risk premium
- Cost of debt
- Tax rate

5. Sensitivity & Visual Analysis

- WACC and terminal growth sensitivity analysis.
- Historical financials versus projected performance.
- Valuation comparison charts.
- Enterprise value to equity value waterfall.
- Terminal value contribution analysis.

6. Financial Ratios & Valuation Checks

The dashboard includes selected financial ratios such as:

- Return on Equity (ROE)
- Return on Capital Employed (ROCE)
- Operating and net profit margins
- Debt-to-equity ratio
- Current ratio
- P/E and P/B ratios, where data is available

It also provides model sanity checks, data warnings and an independent calculation check.

7. Excel Export

Export the selected valuation scenario and supporting model outputs into an Excel workbook for further review.

---

Technology Stack

Technology| Purpose
Python| Core programming language
Streamlit| Interactive web application
Pandas| Financial data processing
NumPy| Numerical calculations
yfinance| Company and market data
Plotly| Interactive charts and visualisations
OpenPyXL| Excel workbook export

Project Structure

DCF-Studio/
│
├── app.py              # Main Streamlit application
├── dcf_core.py         # Financial data processing and DCF engine
├── dcf_charts.py       # Valuation charts and visualisations
├── dcf_ui.py           # UI components and styling
├── requirements.txt    # Project dependencies
│
└── README.md

Installation & Setup

1. Clone the repository

git clone https://github.com/rogerthat-again/Dcf-Studio.git
cd Dcf-Studio

2. Create a virtual environment (recommended)

python -m venv venv

Activate it:

Windows

venv\Scripts\activate

macOS / Linux

source venv/bin/activate

3. Install dependencies

pip install -r requirements.txt

4. Run the application

streamlit run app.py

The application will open in your browser.

---

Valuation Methodology

DCF Studio uses an FCFF-based Discounted Cash Flow approach.

Free Cash Flow to Firm:

FCFF = NOPAT + Depreciation
       - Capital Expenditure
       - Change in Working Capital

Enterprise Value:

Enterprise Value = PV of Forecast FCFF
                   + PV of Terminal Value

Terminal Value (Gordon Growth Model):

Terminal Value = FCFF (Year N+1) / (WACC - g)

Equity Value:

Equity Value = Enterprise Value
               - Net Debt
               - Minority Interest

Intrinsic Value per Share:

Intrinsic Value = Equity Value / Shares Outstanding

The model currently uses a five-year explicit forecast period. The terminal value is calculated using the perpetual growth method.

Important Notes & Limitations

- Financial information is retrieved from external data providers and may be incomplete, delayed, inconsistent or unavailable.
- Automatically suggested assumptions are starting points, not verified analyst forecasts. Users should review and adjust them.
- DCF outputs are highly sensitive to assumptions such as revenue growth, margins, WACC and terminal growth.
- A standard FCFF DCF is generally not appropriate for banks and many financial institutions. The application flags financial-sector companies accordingly.
- The application is an analytical tool, not a source of guaranteed valuations or investment recommendations.
- All financial inputs and valuation outputs should be independently verified before being used in investment decisions.

Disclaimer

DCF Studio is an independent educational and analytical project. It is intended for learning, financial modelling and research purposes only. It does not provide investment advice, buy/sell recommendations or guaranteed estimates of intrinsic value.

The developer is not responsible for investment decisions made using the application. Users should conduct their own research and verify all financial data and assumptions.

Author

Shivam Sanjay Chintawar
BBA (Finance) | BMCC, Pune

GitHub: "@rogerthat-again" (https://github.com/rogerthat-again)

---

Built to explore how financial assumptions translate into business valuation.
