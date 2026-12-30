from dataclasses import dataclass
from typing import Any


@dataclass
class AgentResult:
    output: dict[str, Any]


class BaseAgent:
    name = "base_agent"

    async def run(self, payload: dict[str, Any]) -> AgentResult:
        raise NotImplementedError
