"""A minimal custom-tool framework for agents.

The pattern mirrors what agentic frameworks such as CrewAI use for custom
tools, with two pieces per tool:

1. an **input schema** (a Pydantic model) that declares the fields a tool
   call must provide -- the field descriptions matter, because the agent
   reads them to prepare the call;
2. a **tool class** inheriting from ``BaseTool`` with ``name``,
   ``description``, ``args_schema`` attributes and a ``_run`` method that
   implements the actual logic.

``BaseTool.run`` validates raw arguments against the schema before calling
``_run``, so tools always receive clean, typed input.
"""

from __future__ import annotations

from typing import Any, ClassVar, Type

from pydantic import BaseModel, ValidationError


class ToolError(Exception):
    """Raised when a tool call fails validation or execution."""


class BaseTool:
    """Base class for custom tools.

    Subclasses must define ``name``, ``description``, ``args_schema`` and
    implement ``_run(**kwargs)``.
    """

    name: ClassVar[str] = ""
    description: ClassVar[str] = ""
    args_schema: ClassVar[Type[BaseModel]]

    def run(self, **raw_args: Any) -> str:
        try:
            args = self.args_schema(**raw_args)
        except ValidationError as exc:
            raise ToolError(
                f"invalid arguments for tool '{self.name}': {exc}"
            ) from exc
        return self._run(**args.model_dump())

    def _run(self, **kwargs: Any) -> str:  # pragma: no cover - abstract
        raise NotImplementedError

    def spec(self) -> dict[str, Any]:
        """A JSON-schema-ish spec an LLM agent could use to plan calls."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.args_schema.model_json_schema(),
        }


class ToolRegistry:
    """Keeps the tools an agent is allowed to call."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if not tool.name:
            raise ValueError("tool must define a name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        if name not in self._tools:
            raise ToolError(f"unknown tool: {name!r}")
        return self._tools[name]

    def specs(self) -> list[dict[str, Any]]:
        return [t.spec() for t in self._tools.values()]
