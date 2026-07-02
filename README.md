# agent-currency-tool

A minimal, runnable demonstration of **building custom tools for AI agents**.

Agentic frameworks ship with plenty of built-in tools, but sooner or later you
need your own. The canonical pattern (used by [CrewAI](https://github.com/crewAIInc/crewAI)
and similar frameworks) has two parts per tool:

1. **Input schema** — a Pydantic model declaring the fields a tool call must
   provide. The field *descriptions* matter: an LLM agent reads them to decide
   how to fill in the call.
2. **Tool class** — inherits from a `BaseTool`, declares `name`,
   `description`, and `args_schema`, and implements the logic in `_run()`.

This repo implements that pattern from scratch (so you can see every moving
part) and uses it to build a **real-time currency conversion tool**: instead of
letting an agent guess exchange rates, the tool fetches live rates from
[exchangerate-api.com](https://www.exchangerate-api.com/). A rule-based
query-parser agent then turns natural-language questions
("How much is 100 dollars in euros today?") into validated structured tool
calls — the same job an LLM with structured output does in production, kept
offline here so the demo needs no API keys.

## Code map

| File | Responsibility |
|------|----------------|
| `toolkit.py` | The mini framework: `BaseTool` (schema-validated `run()`), `ToolRegistry`, JSON tool specs |
| `currency_tool.py` | `CurrencyConversionInput` schema + `CurrencyConverterTool` (live API or offline fallback rates) |
| `agent.py` | `RuleBasedParser` (natural language → structured args) and `Agent` (parse → tool call → answer) |
| `main.py` | End-to-end demo: tool spec, direct structured call, validation failure, natural-language queries |
| `requirements.txt` | pydantic, requests |

## Architecture

```mermaid
flowchart LR
    U[User query] --> P[RuleBasedParser<br/>swap for an LLM in prod]
    P -->|amount, from, to| A[Agent]
    A --> R[ToolRegistry]
    R --> T[CurrencyConverterTool]
    T --> S{{CurrencyConversionInput<br/>pydantic validation}}
    S -->|valid| RUN[_run]
    S -->|invalid| ERR[ToolError]
    RUN -->|EXCHANGE_RATE_API_KEY set| API[exchangerate-api.com]
    RUN -->|no key| OFF[Offline indicative table]
    API --> ANS[Formatted answer]
    OFF --> ANS
```

## Run it

```bash
pip install -r requirements.txt
python main.py                 # offline mode, indicative rates
```

For live rates, get a free key from <https://www.exchangerate-api.com/> and
set it as an environment variable (placeholder only — never commit real keys):

```bash
# .env / shell
export EXCHANGE_RATE_API_KEY=your_key_here
python main.py
```

## Extending

- Add a tool: subclass `BaseTool`, define a Pydantic schema, register it.
- Use with CrewAI: the classes map one-to-one to `crewai.tools.BaseTool` and
  its `args_schema` — move `_run` over unchanged.
- Upgrade the parser: replace `RuleBasedParser.parse` with an LLM call that
  returns the same `ParsedQuery` structure.

## Upstream projects

- CrewAI custom tools: <https://docs.crewai.com/en/learn/create-custom-tools>
- ExchangeRate-API: <https://www.exchangerate-api.com/>
