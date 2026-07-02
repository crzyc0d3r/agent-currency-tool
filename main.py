"""Demo: a custom currency-conversion tool wired into a tiny agent.

Runs fully offline by default (indicative built-in rates). Export
EXCHANGE_RATE_API_KEY (free key from exchangerate-api.com) to fetch live
rates instead.
"""

from __future__ import annotations

import json
import os

from agent import Agent
from currency_tool import CurrencyConverterTool
from toolkit import ToolError, ToolRegistry


def main() -> None:
    registry = ToolRegistry()
    registry.register(CurrencyConverterTool())
    agent = Agent(registry)

    mode = "LIVE" if os.environ.get("EXCHANGE_RATE_API_KEY") else "OFFLINE"
    print(f"mode: {mode} (set EXCHANGE_RATE_API_KEY for live rates)\n")

    print("Tool spec the agent sees:")
    print(json.dumps(registry.specs(), indent=2)[:800], "...\n")

    print("--- 1) Structured tool call (what a framework does internally) ---")
    tool = registry.get("currency_converter")
    print(tool.run(amount=100, from_currency="USD", to_currency="EUR"))

    print("\n--- 2) Schema validation catches bad calls ---")
    try:
        tool.run(amount=-5, from_currency="USD", to_currency="EUR")
    except ToolError as exc:
        print(f"rejected as expected: {str(exc).splitlines()[0]}")

    print("\n--- 3) Natural-language queries via the parser agent ---")
    queries = [
        "How much is 100 dollars in euros today?",
        "convert 2500 yen to pounds",
        "what's 9.5 EUR in INR?",
        "how many francs is a coffee?",  # no amount -> graceful failure
    ]
    for q in queries:
        print(f"user : {q}")
        print(f"{agent.answer(q)}\n")


if __name__ == "__main__":
    main()
