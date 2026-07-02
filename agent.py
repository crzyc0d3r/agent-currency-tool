"""A query-parser agent that turns natural language into tool calls.

Structured inputs like ``{"amount": 100, "from_currency": "USD", ...}`` are
easy to pass to a tool directly. Real user queries look like:

    "How much is 100 dollars in euros today?"

Production systems use an LLM call with structured output for this step.
To keep the demo free of API keys, ``RuleBasedParser`` does the same job
with regexes and a currency-name dictionary, and ``Agent`` wires the parsed
result to the registered tool. Swap the parser for an LLM without touching
anything else.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from toolkit import ToolError, ToolRegistry

_CURRENCY_WORDS = {
    "dollar": "USD", "dollars": "USD", "usd": "USD", "buck": "USD", "bucks": "USD",
    "euro": "EUR", "euros": "EUR", "eur": "EUR",
    "pound": "GBP", "pounds": "GBP", "gbp": "GBP", "sterling": "GBP",
    "yen": "JPY", "jpy": "JPY",
    "rupee": "INR", "rupees": "INR", "inr": "INR",
    "franc": "CHF", "francs": "CHF", "chf": "CHF",
    "cad": "CAD", "aud": "AUD",
}

_AMOUNT_RE = re.compile(r"(\d+(?:[.,]\d+)?)")


@dataclass
class ParsedQuery:
    amount: float
    from_currency: str
    to_currency: str


class ParseFailure(Exception):
    pass


class RuleBasedParser:
    """Extracts (amount, from_currency, to_currency) from a query string."""

    def parse(self, query: str) -> ParsedQuery:
        text = query.lower()
        amount_match = _AMOUNT_RE.search(text)
        if not amount_match:
            raise ParseFailure(f"no amount found in query: {query!r}")
        amount = float(amount_match.group(1).replace(",", "."))

        codes: list[str] = []
        for token in re.findall(r"[a-z]+", text):
            code = _CURRENCY_WORDS.get(token)
            if code and (not codes or codes[-1] != code):
                codes.append(code)
        if len(codes) < 2:
            raise ParseFailure(
                f"could not find two currencies in query: {query!r}"
            )
        return ParsedQuery(amount=amount, from_currency=codes[0], to_currency=codes[1])


class Agent:
    """A tiny agent: parse the query, pick the tool, call it, answer."""

    def __init__(self, registry: ToolRegistry, parser: RuleBasedParser | None = None):
        self.registry = registry
        self.parser = parser or RuleBasedParser()

    def answer(self, query: str) -> str:
        try:
            parsed = self.parser.parse(query)
        except ParseFailure as exc:
            return f"[agent] sorry, I couldn't parse that: {exc}"

        tool = self.registry.get("currency_converter")
        try:
            result = tool.run(
                amount=parsed.amount,
                from_currency=parsed.from_currency,
                to_currency=parsed.to_currency,
            )
        except ToolError as exc:
            return f"[agent] tool call failed: {exc}"
        return f"[agent] {result}"
