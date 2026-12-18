import json
import time
from typing import Literal

from pydantic import BaseModel, Field

StopReason = Literal[
    "final_answer",
    "needs_human",
    "max_iterations",
    "budget_exceeded",
    "timeout",
    "error",
]


class AgentState(BaseModel):
    goal: str
    messages: list = Field(default_factory=list)
    iteration: int = 0
    max_iterations: int = 5
    tokens_used: int = 0
    max_tokens: int = 10_000
    stop_reason: StopReason | None = None
    seen_tool_calls: set[str] = Field(default_factory=set)
    max_seconds: float = 30.0
    started_at: float = Field(default_factory=time.monotonic)
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def is_running(self) -> bool:
        return self.stop_reason is None

    def next_iteration(self) -> bool:
        if not self.is_running:
            return False
        if time.monotonic() - self.started_at >= self.max_seconds:
            self.stop_reason = "timeout"
            return False
        if self.iteration >= self.max_iterations:
            self.stop_reason = "max_iterations"
            return False
        self.iteration += 1
        return True
        
    def stop(self, reason: StopReason) -> None:
        self.stop_reason = reason

    def record_token_usage(self, token_count: int) -> bool:
        # Add the tokens Gemini says this one request used to our running total.
        self.tokens_used += token_count
        if self.tokens_used >= self.max_tokens:
            self.stop("budget_exceeded")
            return False
        return True

    def record_tool_call(self, name: str, args: dict | None, allow_repeat: bool = False) -> bool:
        signature = json.dumps(
            [name, args or {}],
            sort_keys=True,
            separators=(",", ":"),
        )
        if allow_repeat:
            return True
        if signature in self.seen_tool_calls:
            return False
        self.seen_tool_calls.add(signature)
        return True
    
    def record_split_usage(self, input_tokens: int | None, output_tokens: int | None) -> None:
        self.input_tokens += input_tokens or 0
        self.output_tokens += output_tokens or 0

class AgentStopped(RuntimeError):
    """Raised when the agent stops without a final answer."""

    def __init__(self, stop_reason: str, message: str):
        super().__init__(message)
        self.stop_reason = stop_reason