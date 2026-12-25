"""market_data.py - share-price retrieval with validation and a free-provider fallback chain.

Providers, tried in order (all free, none needs a credit card):
  1. Yahoo Finance via the yfinance library   (no key)
  2. Yahoo Finance chart API called directly   (no key; same company's data, different code path)
  3. Alpha Vantage GLOBAL_QUOTE for the BSE listing (free key, 25 requests/day; optional)

A price is only returned if it passes validate_quote(). Nothing here ever invents a price: when every
provider fails, get_price_quote() returns quote=None together with the reason each provider failed.
"""
from __future__ import annotations

import logging
import math
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import requests

log = logging.getLogger("dcf.market_data")

MAX_STALE_DAYS = 10     # older than this: rejected
WARN_STALE_DAYS = 4     # older than this: accepted with a warning (weekends and holidays are normal)
MAX_REFERENCE_GAP = 0.40
UA = {"User-Agent": "Mozilla/5.0 (compatible; DCF-Studio/1.0)"}


class ProviderError(Exception):
    """A provider could not supply a usable quote. The message is safe to show to the user."""


class ProviderNotConfigured(ProviderError):
    """The provider needs a free API key that has not been configured."""


@dataclass(frozen=True)
class Quote:
    price: float
    source: str
    symbol: str                      # symbol as the provider reports it, e.g. RELIANCE.NS
    exchange: str                    # "NSE" or "BSE"
    currency: str | None
    price_date: datetime | None      # when the price was struck (UTC), if the provider says
    retrieved_at: datetime
    verified: bool = True            # False: company identity matched by ticker only
    note: str = ""


@dataclass
class Attempt:
    provider: str
    ok: bool
    detail: str


@dataclass
class QuoteResult:
    quote: Quote | None
    attempts: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def failure_summary(self) -> str:
        return "; ".join(f"{a.provider}: {a.detail}" for a in self.attempts if not a.ok) or "no provider was tried"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def retry(fn, attempts: int = 3, base_delay: float = 0.7, sleep=time.sleep):
    """Run fn(); on failure wait base_delay * 2**n and retry. ProviderNotConfigured is never retried."""
    last = None
    for n in range(attempts):
        try:
            return fn()
        except ProviderNotConfigured:
            raise
        except Exception as e:  # noqa: BLE001 - any network or parsing failure is retried
            last = e
            log.warning("attempt %d/%d failed: %s", n + 1, attempts, type(e).__name__)
            if n < attempts - 1:
                sleep(base_delay * (2 ** n))
    raise last


def get_secret(name: str) -> str | None:
    """API keys come from environment variables or Streamlit secrets, never from source code."""
    v = os.environ.get(name)
    if v and v.strip():
        return v.strip()
    try:
        import streamlit as st
        v = st.secrets.get(name)
        return str(v).strip() if v else None
    except Exception:  # noqa: BLE001 - no secrets file is a normal situation
        return None


def _scrub(text: str, *secrets: str | None) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "***")
    return text


def _to_float(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _as_utc(ts) -> datetime | None:
    if ts is None:
        return None
    try:
        if hasattr(ts, "to_pydatetime"):
            ts = ts.to_pydatetime()
        if isinstance(ts, (int, float)):
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        if ts.tzinfo is None:
            return ts.replace(tzinfo=timezone.utc)
        return ts.astimezone(timezone.utc)
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- validation
def validate_quote(q: Quote | None, expected_symbol: str, now: datetime | None = None,
                   reference_price: float | None = None) -> tuple[bool, list[str], list[str]]:
    """Return (ok, problems, warnings). A quote is usable only when problems is empty."""
    problems, warnings = [], []
    if q is None:
        return False, ["no quote returned"], warnings
    now = now or _utcnow()
    if isinstance(q.price, bool) or not isinstance(q.price, (int, float)):
        problems.append("price is not a number")
    elif not math.isfinite(q.price):
        problems.append("price is not finite")
    elif q.price <= 0:
        problems.append(f"price {q.price} is not above zero")
    if not q.source:
        problems.append("source is unknown")
    if q.retrieved_at is None:
        problems.append("retrieval time is missing")
    if q.exchange not in ("NSE", "BSE"):
        problems.append(f"exchange '{q.exchange}' is not NSE or BSE")
    if q.currency not in (None, "INR"):
        problems.append(f"currency is {q.currency}, expected INR")
    if (q.symbol or "").upper().split(".")[0] != expected_symbol.upper():
        problems.append(f"quote is for '{q.symbol}', not '{expected_symbol}'")
    if q.price_date is not None:
        age = (now - q.price_date).days
        if age > MAX_STALE_DAYS:
            problems.append(f"price is {age} days old")
        elif age > WARN_STALE_DAYS:
            warnings.append(f"Price is {age} days old (dated {q.price_date:%d %b %Y}).")
    if (not problems and reference_price and reference_price > 0
            and abs(q.price / reference_price - 1) > MAX_REFERENCE_GAP):
        problems.append(f"price {q.price:,.2f} differs from reference {reference_price:,.2f} by more than "
                        f"{MAX_REFERENCE_GAP:.0%}")
    return not problems, problems, warnings


# ---------------------------------------------------------------- providers
def _yf_ticker(symbol: str):
    import yfinance as yf
    return yf.Ticker(symbol)


def provider_yfinance(symbol: str) -> Quote:
    t = _yf_ticker(f"{symbol}.NS")
    hist = t.history(period="5d")        # get_price_quote already retries the whole provider
    closes = hist["Close"].dropna() if hist is not None and len(hist) and "Close" in hist else None
    last_close = _to_float(closes.iloc[-1]) if closes is not None and len(closes) else None
    last_date = _as_utc(closes.index[-1]) if closes is not None and len(closes) else None
    meta = {}
    try:
        meta = dict(getattr(t, "history_metadata", None) or {})
    except Exception:  # noqa: BLE001
        pass
    live = None
    try:
        live = _to_float(t.fast_info["lastPrice"])
    except Exception:  # noqa: BLE001
        pass
    price = live if live and live > 0 else last_close
    if price is None:
        raise ProviderError("returned no price")
    when = _as_utc(meta.get("regularMarketTime")) or last_date
    return Quote(price=price, source="Yahoo Finance", symbol=meta.get("symbol") or f"{symbol}.NS", exchange="NSE",
                 currency=meta.get("currency") or "INR", price_date=when, retrieved_at=_utcnow())


def provider_yahoo_chart(symbol: str) -> Quote:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.NS"
    r = requests.get(url, params={"range": "5d", "interval": "1d"}, headers=UA, timeout=10)
    if r.status_code != 200:
        raise ProviderError(f"HTTP {r.status_code}")
    try:
        meta = r.json()["chart"]["result"][0]["meta"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise ProviderError("unexpected response format") from None
    price = _to_float(meta.get("regularMarketPrice"))
    if price is None:
        raise ProviderError("response has no price")
    return Quote(price=price, source="Yahoo Finance (chart API)", symbol=str(meta.get("symbol", "")),
                 exchange="NSE", currency=meta.get("currency"), price_date=_as_utc(meta.get("regularMarketTime")),
                 retrieved_at=_utcnow())


def provider_alpha_vantage(symbol: str) -> Quote:
    key = get_secret("ALPHA_VANTAGE_API_KEY")
    if not key:
        raise ProviderNotConfigured("not configured (no ALPHA_VANTAGE_API_KEY)")
    try:
        r = requests.get("https://www.alphavantage.co/query", timeout=12, headers=UA,
                         params={"function": "GLOBAL_QUOTE", "symbol": f"{symbol}.BSE", "apikey": key})
    except requests.RequestException as e:
        raise ProviderError(_scrub(f"network error ({type(e).__name__})", key)) from None
    if r.status_code != 200:
        raise ProviderError(f"HTTP {r.status_code}")
    try:
        data = r.json()
    except ValueError:
        raise ProviderError("response was not JSON") from None
    if not isinstance(data, dict):
        raise ProviderError("unexpected response format")
    if any(k in data for k in ("Note", "Information", "Error Message")):
        raise ProviderError("request rejected (invalid key, daily limit of 25 reached, or unknown symbol)")
    gq = data.get("Global Quote")
    if not isinstance(gq, dict) or not gq:
        raise ProviderError("no BSE quote found for this symbol")
    price = _to_float(gq.get("05. price"))
    if price is None:
        raise ProviderError("response has no price")
    day = None
    try:
        day = datetime.strptime(gq.get("07. latest trading day", ""), "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        pass
    return Quote(price=price, source="Alpha Vantage (BSE listing)", symbol=str(gq.get("01. symbol", "")),
                 exchange="BSE", currency=None, price_date=day, retrieved_at=_utcnow(), verified=False,
                 note="BSE price, matched to the NSE symbol by ticker only. Currency assumed INR.")


PROVIDERS = [("Yahoo Finance", provider_yfinance),
             ("Yahoo Finance (chart API)", provider_yahoo_chart),
             ("Alpha Vantage (BSE)", provider_alpha_vantage)]


def get_price_quote(symbol: str, reference_price: float | None = None, providers=None,
                    now: datetime | None = None, sleep=time.sleep) -> QuoteResult:
    """Try each provider in turn and return the first quote that passes validation. Never raises."""
    res = QuoteResult(quote=None)
    for name, fn in (providers if providers is not None else PROVIDERS):
        try:
            q = retry(lambda: fn(symbol), attempts=2, sleep=sleep)
        except ProviderNotConfigured as e:
            res.attempts.append(Attempt(name, False, str(e)))
            continue
        except Exception as e:  # noqa: BLE001
            detail = e.args[0] if isinstance(e, ProviderError) and e.args else f"failed ({type(e).__name__})"
            res.attempts.append(Attempt(name, False, str(detail)))
            continue
        ok, problems, warns = validate_quote(q, symbol, now, reference_price)
        if not ok:
            res.attempts.append(Attempt(name, False, "rejected: " + "; ".join(problems)))
            continue
        if not q.verified and not reference_price:
            warns = warns + [q.note + " Confirm it against NSE before relying on market comparisons."]
        res.attempts.append(Attempt(name, True, "ok"))
        res.quote, res.warnings = q, warns
        return res
    return res
