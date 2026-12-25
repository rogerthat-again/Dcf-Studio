"""dcf_validation.py - classification, anomaly detection and data-quality checks (no network access here)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- company classification
# Symbol lists are a fallback for when Yahoo's sector/industry is missing. They are NOT exhaustive.
BANK_SYMBOLS = {"HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "BANKBARODA", "PNB", "CANBK",
                "UNIONBANK", "IDFCFIRSTB", "FEDERALBNK", "AUBANK", "BANDHANBNK", "YESBANK", "RBLBANK", "IDBI",
                "INDIANB", "BANKINDIA", "CENTRALBK", "UCOBANK", "IOB", "MAHABANK", "KARURVYSYA", "CUB", "DCBBANK",
                "TMB", "SOUTHBANK", "J&KBANK", "CSBBANK", "UJJIVANSFB", "EQUITASBNK", "ESAFSFB", "SURYODAY",
                "UTKARSHBNK", "CAPITALSFB", "PSB", "DHANBANK", "KTKBANK", "JSFB"}
NBFC_SYMBOLS = {"BAJFINANCE", "BAJAJFINSV", "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN", "MANAPPURAM", "LICHSGFIN", "PFC",
                "RECLTD", "IRFC", "HUDCO", "M&MFIN", "POONAWALLA", "ABCAPITAL", "LTF", "L&TFH", "SBICARD", "JIOFIN",
                "IIFL", "CANFINHOME", "PNBHOUSING", "AAVAS", "HOMEFIRST", "APTUS", "CREDITACC", "SUNDARMFIN",
                "TATACAP", "PIRAMALFIN"}
INSURANCE_SYMBOLS = {"SBILIFE", "HDFCLIFE", "ICICIPRULI", "LICI", "ICICIGI", "NIACL", "GICRE", "STARHEALTH", "NIVABUPA",
                     "GODIGIT", "MAXFSL", "NEWINDIA"}
OTHER_FIN_SYMBOLS = {"HDFCAMC", "CDSL", "BSE", "MCX", "ANGELONE", "CAMS", "KFINTECH", "NAM-INDIA", "UTIAMC",
                     "360ONE", "NUVAMA", "MOTILALOFS"}


@dataclass(frozen=True)
class Classification:
    category: str    # bank | nbfc | insurance | other_financial | non_financial | unknown
    reason: str
    basis: str       # "yahoo" | "name/symbol" | "none"

    @property
    def is_financial(self) -> bool:
        return self.category in ("bank", "nbfc", "insurance", "other_financial")


def classify_company(symbol: str, name: str | None, sector: str | None, industry: str | None) -> Classification:
    """Yahoo sector/industry first, then company name, then a maintained symbol list."""
    sym, nm = (symbol or "").upper(), (name or "")
    sec, ind = (sector or "").lower(), (industry or "").lower()
    if ind:
        if "bank" in ind:
            return Classification("bank", f"Yahoo industry '{industry}'", "yahoo")
        if "insur" in ind:
            return Classification("insurance", f"Yahoo industry '{industry}'", "yahoo")
        if re.search(r"credit services|mortgage finance|consumer lending|specialty finance", ind):
            return Classification("nbfc", f"Yahoo industry '{industry}'", "yahoo")
    if "financial" in sec:
        # a financial sector but an industry we did not recognise (for example asset management, exchanges)
        if re.search(r"\bbank(s|ing)?\b", nm, re.I):
            return Classification("bank", f"Yahoo sector '{sector}' and the name contains 'Bank'", "yahoo")
        return Classification("other_financial", f"Yahoo sector '{sector}', industry '{industry or 'unavailable'}'", "yahoo")
    if re.search(r"\bbank\b", nm, re.I) or sym in BANK_SYMBOLS:
        return Classification("bank", "company name or NSE symbol matches a known bank", "name/symbol")
    if re.search(r"\binsurance\b|\blife\b.*\b(corp|insurance)\b", nm, re.I) or sym in INSURANCE_SYMBOLS:
        return Classification("insurance", "company name or NSE symbol matches a known insurer", "name/symbol")
    if re.search(r"\b(finance|finserv|financial|microfin\w*|housing finance|leasing|credit)\b", nm, re.I) \
            or sym in NBFC_SYMBOLS:
        return Classification("nbfc", "company name or NSE symbol matches a known lender/NBFC", "name/symbol")
    if sym in OTHER_FIN_SYMBOLS:
        return Classification("other_financial", "NSE symbol matches a known financial-services business", "name/symbol")
    if sec:
        return Classification("non_financial", f"Yahoo sector '{sector}'", "yahoo")
    return Classification("unknown", "sector unavailable and no name/symbol match", "none")


FIN_WARNINGS = {
    "bank": "CRITICAL WARNING: This looks like a bank. A standard FCFF DCF is not suitable for banks, because debt is "
            "part of their operating business and free cash flow to the firm has no clear meaning. Do not rely on this value.",
    "insurance": "CRITICAL WARNING: This looks like an insurance company. A standard FCFF DCF is not suitable, because "
                 "float, reserves and regulatory capital drive value. Do not rely on this value.",
    "nbfc": "WARNING: This looks like an NBFC or lender. A standard FCFF DCF is generally unsuitable for lenders, "
            "because debt is their raw material. Treat this value as unreliable.",
    "other_financial": "WARNING: This is a financial-services business. A standard FCFF DCF may not fit its balance "
                       "sheet, so treat the result with caution.",
}


# ---------------------------------------------------------------- revenue history checks
def year_gaps(rev: pd.Series) -> list[tuple[int, int]]:
    ys = [int(y) for y in rev.dropna().index]
    return [(a, b) for a, b in zip(ys, ys[1:]) if b - a > 1]


def consecutive_yoy(rev: pd.Series) -> list[tuple[int, int, float, float, float]]:
    """(year0, year1, rev0, rev1, change) for pairs of consecutive fiscal years with positive revenue only."""
    s = rev.dropna()
    out = []
    for (y0, r0), (y1, r1) in zip(s.items(), list(s.items())[1:]):
        if int(y1) - int(y0) == 1 and r0 > 0 and r1 > 0:
            out.append((int(y0), int(y1), float(r0), float(r1), float(r1 / r0 - 1)))
    return out


def cagr_span(rev: pd.Series) -> float | None:
    """CAGR over the real number of years between first and last data point (not the number of rows)."""
    s = rev.dropna()
    s = s[s > 0]
    if len(s) < 2:
        return None
    span = int(s.index[-1]) - int(s.index[0])
    return float((s.iloc[-1] / s.iloc[0]) ** (1 / span) - 1) if span > 0 else None


@dataclass(frozen=True)
class RevenueAnomaly:
    kind: str            # "annual" | "ttm"
    label0: str
    label1: str
    value0: float
    value1: float
    change: float
    year1: int | None = None

    def describe(self) -> str:
        return (f"Revenue fell {abs(self.change):.0%} from {self.label0} (₹{self.value0:,.0f} cr) to "
                f"{self.label1} (₹{self.value1:,.0f} cr).")


def find_revenue_anomalies(rev: pd.Series, ttm: float | None = None, threshold: float = -0.20) -> list[RevenueAnomaly]:
    """Declines worse than `threshold`, only between consecutive fiscal years, plus latest-FY vs trailing-12-months."""
    out = [RevenueAnomaly("annual", f"FY{y0}", f"FY{y1}", r0, r1, ch, y1)
           for y0, y1, r0, r1, ch in consecutive_yoy(rev) if ch < threshold]
    s = rev.dropna()
    if ttm and ttm > 0 and len(s) and s.iloc[-1] > 0 and ttm / s.iloc[-1] - 1 < threshold:
        out.append(RevenueAnomaly("ttm", f"FY{int(s.index[-1])}", "the latest 4 quarters", float(s.iloc[-1]),
                                  float(ttm), float(ttm / s.iloc[-1] - 1)))
    return out


def comparable_segment(rev: pd.Series, anomalies: list[RevenueAnomaly]) -> pd.Series:
    """Revenue years after the last annual break. Empty if the break is in the trailing quarters."""
    s = rev.dropna()
    if any(a.kind == "ttm" for a in anomalies):
        return s.iloc[0:0]
    breaks = [a.year1 for a in anomalies if a.year1 is not None]
    return s[s.index >= max(breaks)] if breaks else s


# ---------------------------------------------------------------- headline evidence (supporting evidence only)
_PATTERNS = {
    "demerger": r"\bde-?merg\w*|\bspin[- ]?offs?\b|\bhiv(?:e|ed|ing)[- ]off\b|\bscheme of arrangement\b",
    "merger": r"\bmerg(?:er|ers|es|ed|ing)\b|\bamalgamat\w*",
    "acquisition": r"\bacquir\w*|\bacquisitions?\b|\btakeover\b",
    "divestment": r"\bdivest\w*|\bstake sale\b|\bsells? (?:its )?(?:stake|unit|business|division)\b",
}
_GENERIC = {"limited", "ltd", "corporation", "corp", "company", "co", "the", "of", "and", "india", "industries"}


def _company_words(name: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9&]+", name.lower()) if w not in _GENERIC][:2]


def mentions_company(title: str, name: str) -> bool:
    words = _company_words(name)
    t = title.lower()
    return bool(words) and all(w in t for w in words)


def classify_headlines(items: list[dict], name: str) -> dict[str, list[dict]]:
    """Group headlines that mention the company by event type. This is evidence, never proof."""
    out: dict[str, list[dict]] = {k: [] for k in _PATTERNS}
    for it in items or []:
        title = it.get("title", "")
        if not mentions_company(title, name):
            continue
        for kind, pat in _PATTERNS.items():
            if re.search(pat, title, re.I):
                out[kind].append(it)
    return {k: v for k, v in out.items() if v}


def evidence_text(found: dict[str, list[dict]]) -> str:
    if "demerger" in found:
        it = found["demerger"][0]
        return (f"Headlines mention a demerger or spin-off ('{it['title']}', {it.get('source', '')}, "
                f"{it.get('date', '')}). That is supporting evidence only and is NOT confirmed.")
    for kind, label in (("divestment", "a divestment"), ("merger", "a merger"), ("acquisition", "an acquisition")):
        if kind in found:
            it = found[kind][0]
            return (f"Headlines mention {label} ('{it['title']}', {it.get('source', '')}, {it.get('date', '')}), "
                    "which could also change reported revenue. Not confirmed as the cause.")
    return "No headline clearly explains the change, so the cause (restructuring, accounting change or real decline) is unknown."


# ---------------------------------------------------------------- data quality
def validate_company_data(cd, now: datetime | None = None) -> list[tuple[str, str]]:
    """Return (level, message) pairs; level is 'bad', 'warn' or 'ok'. Distinguishes missing from zero."""
    now = now or datetime.now()
    out: list[tuple[str, str]] = []
    h = cd.hist
    has = lambda c: h is not None and c in getattr(h, "columns", []) and h[c].notna().any()
    if not has("revenue"):
        out.append(("bad", "No annual revenue was found. Enter the starting revenue manually."))
    else:
        rev = h["revenue"].dropna()
        if (rev <= 0).any():
            out.append(("bad", "Revenue is zero or negative in at least one year, which is not valid for this model."))
        if rev.abs().max() > 5e7:
            out.append(("warn", "Revenue is implausibly large (over 50 million crore rupees). The units or currency may be wrong."))
        for a, b in year_gaps(rev):
            out.append(("warn", f"No annual figures between FY{a} and FY{b}. Growth is measured over the real span, "
                                "and year-on-year checks skip the gap."))
        latest = int(rev.index[-1])
        if latest < now.year - 2:
            out.append(("warn", f"The latest annual statement is FY{latest}, which looks out of date."))
    if getattr(cd, "dup_years", None):
        out.append(("warn", f"Two statements fell in the same calendar year ({', '.join(map(str, cd.dup_years))}); "
                            "only the first was used."))
    for col, label in (("ebit", "operating income (EBIT)"), ("da", "depreciation"), ("capex", "capital expenditure")):
        if has("revenue") and not has(col):
            out.append(("bad", f"No {label} history was found, so a default assumption is used for it instead of company data. Review it in the sidebar."))
    if has("revenue") and not (has("tax") and has("pretax")):
        out.append(("warn", "No tax history was found, so a 25% tax rate is assumed."))
    if has("revenue") and has("ebit"):
        m = (h["ebit"] / h["revenue"]).replace([np.inf, -np.inf], np.nan).dropna()
        if len(m) and (m.abs() > 1).any():
            out.append(("warn", "An EBIT margin above 100% or below -100% appears in the history. Check units."))
    if has("da") and (h["da"].dropna() < 0).any():
        out.append(("warn", "Depreciation is negative in the history, which is unusual. Check the source."))
    if cd.debt_cr is None and cd.cash_cr is None:
        out.append(("bad", "Neither debt nor cash was found, so net debt is shown as 0. Enter it manually."))
    elif cd.debt_cr is None:
        out.append(("bad", "Debt was not found and is treated as 0, so net debt is understated and the value per share overstated. Enter it manually."))
    elif cd.cash_cr is None:
        out.append(("bad", "Cash was not found and is treated as 0, so net debt is overstated and the value per share understated. Enter it manually."))
    if cd.minority_cr is None:
        out.append(("warn", "Minority interest was not reported and is treated as 0. That is correct only if the company has none."))
    if not cd.shares:
        out.append(("bad", "Shares outstanding could not be found. Enter the share count manually."))
    out.append(("warn", "Working capital is an assumption (a share of the revenue increase). It is not read from the balance sheet."))
    return out


def describe_sources(cd) -> list[str]:
    lines = []
    s = getattr(cd, "sources", {}) or {}
    for key, label in (("price", "Share price"), ("shares", "Share count"), ("statements", "Financial statements"),
                       ("profile", "Company profile")):
        if s.get(key):
            lines.append(f"{label}: {s[key]}")
    return lines
