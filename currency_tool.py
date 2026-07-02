"""A real-time currency conversion tool.

Instead of letting an agent guess exchange rates (a guaranteed
hallucination), we give it a tool that fetches live rates.

Live mode requires a free API key from https://www.exchangerate-api.com/
exported as the ``EXCHANGE_RATE_API_KEY`` environment variable. Without a
key, the tool falls back to a small built-in table of static rates so the
demo stays runnable offline (clearly labelled as indicative).
"""

from __future__ import annotations

import os

from pydantic import BaseModel, Field

from toolkit import BaseTool, ToolError

# Indicative offline fallback rates, 1 unit of base -> USD.
_OFFLINE_USD_RATES = {
    "USD": 1.0,
    "EUR": 1.09,
    "GBP": 1.27,
    "JPY": 0.0067,
    "INR": 0.012,
    "CHF": 1.12,
    "CAD": 0.73,
    "AUD": 0.66,
}


class CurrencyConversionInput(BaseModel):
    """Input schema. Field descriptions guide the agent's tool calls."""

    amount: float = Field(
        ..., gt=0, description="The amount of money to convert, e.g. 100"
    )
    from_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="ISO 4217 code of the source currency, e.g. 'USD'",
    )
    to_currency: str = Field(
        ...,
        min_length=3,
        max_length=3,
        description="ISO 4217 code of the target currency, e.g. 'EUR'",
    )


class CurrencyConverterTool(BaseTool):
    name = "currency_converter"
    description = (
        "Converts an amount between two currencies using live exchange "
        "rates (or an offline indicative table when no API key is set)."
    )
    args_schema = CurrencyConversionInput

    def _run(self, amount: float, from_currency: str, to_currency: str) -> str:
        src = from_currency.upper()
        dst = to_currency.upper()
        api_key = os.environ.get("EXCHANGE_RATE_API_KEY")
        if api_key:
            rate, source = self._live_rate(api_key, src, dst)
        else:
            rate, source = self._offline_rate(src, dst)
        converted = amount * rate
        return (
            f"{amount:,.2f} {src} = {converted:,.2f} {dst} "
            f"(rate {rate:.6f}, source: {source})"
        )

    @staticmethod
    def _live_rate(api_key: str, src: str, dst: str) -> tuple[float, str]:
        import requests  # imported lazily so offline mode has no hard dep

        url = f"https://v6.exchangerate-api.com/v6/{api_key}/pair/{src}/{dst}"
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise ToolError(f"exchange-rate API request failed: {exc}") from exc
        payload = resp.json()
        if payload.get("result") != "success":
            raise ToolError(
                f"exchange-rate API error: {payload.get('error-type', 'unknown')}"
            )
        return float(payload["conversion_rate"]), "exchangerate-api.com (live)"

    @staticmethod
    def _offline_rate(src: str, dst: str) -> tuple[float, str]:
        try:
            usd_src = _OFFLINE_USD_RATES[src]
            usd_dst = _OFFLINE_USD_RATES[dst]
        except KeyError as exc:
            known = ", ".join(sorted(_OFFLINE_USD_RATES))
            raise ToolError(
                f"unknown currency code {exc.args[0]!r} in offline mode "
                f"(known: {known}). Set EXCHANGE_RATE_API_KEY for live rates."
            ) from None
        return usd_src / usd_dst, "built-in table (offline, indicative)"
