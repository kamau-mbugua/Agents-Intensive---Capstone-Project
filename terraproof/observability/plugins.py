"""
TerraProof Custom Plugins

Custom ADK plugins for forensic case observability, metrics tracking,
and agent lifecycle monitoring.

Plugins:
    - ForensicTracePlugin: Complete evidence trace logging
    - MetricsPlugin: Performance and usage metrics collection
    - CaseContextPlugin: Case-specific context management

Usage:
    >>> from terraproof.observability import ForensicTracePlugin, MetricsPlugin
    >>> from google.adk.runners import InMemoryRunner
    >>>
    >>> runner = InMemoryRunner(
    ...     agent=orchestrator_agent,
    ...     plugins=[ForensicTracePlugin(), MetricsPlugin()]
    ... )
"""

import time
import logging
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass, field

from google.adk.agents.base_agent import BaseAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.plugins.base_plugin import BasePlugin

from terraproof.observability.logging_config import get_logger


# ─────────────────────────────────────────────────────────────────────────────
# Data Classes for Metrics
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class AgentMetrics:
    """Metrics for a single agent invocation."""
    agent_name: str
    start_time: float = 0.0
    end_time: float = 0.0
    duration_ms: float = 0.0
    tool_calls: int = 0
    llm_calls: int = 0
    errors: int = 0
    success: bool = True


@dataclass
class CaseMetrics:
    """Metrics for a complete forensic case analysis."""
    case_id: str
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    agent_metrics: dict = field(default_factory=dict)
    total_tool_calls: int = 0
    total_llm_calls: int = 0
    total_errors: int = 0
    pipeline_stages_completed: int = 0
    verdict: Optional[str] = None


# ─────────────────────────────────────────────────────────────────────────────
# Forensic Trace Plugin
# ─────────────────────────────────────────────────────────────────────────────

class ForensicTracePlugin(BasePlugin):
    """
    Plugin for complete forensic evidence trace logging.

    Captures all agent, tool, and LLM events with timestamps for
    creating a complete audit trail of the forensic analysis.

    Attributes:
        trace: List of all trace events
        current_case_id: Active case identifier

    Usage:
        >>> plugin = ForensicTracePlugin()
        >>> runner = InMemoryRunner(agent=agent, plugins=[plugin])
        >>> await runner.run("Analyze parcel PLT-2024-001")
        >>> print(plugin.get_trace())
    """

    def __init__(self, case_id: Optional[str] = None):
        super().__init__(name="forensic_trace")
        self.logger = get_logger("terraproof.trace")
        self.trace: list[dict] = []
        self.current_case_id = case_id
        self._sequence = 0

    def _add_trace_event(
        self,
        event_type: str,
        agent_name: Optional[str] = None,
        tool_name: Optional[str] = None,
        details: Optional[dict] = None
    ) -> dict:
        """Add an event to the trace."""
        self._sequence += 1
        event = {
            "sequence": self._sequence,
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "case_id": self.current_case_id,
            "agent_name": agent_name,
            "tool_name": tool_name,
            "details": details or {}
        }
        self.trace.append(event)
        return event

    def set_case_id(self, case_id: str) -> None:
        """Set the current case ID for trace context."""
        self.current_case_id = case_id
        self._add_trace_event("case_started", details={"case_id": case_id})

    async def before_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Log agent start event."""
        event = self._add_trace_event(
            "agent_started",
            agent_name=agent.name,
            details={"description": getattr(agent, "description", "")}
        )
        self.logger.info(
            f"Agent started: {agent.name}",
            extra={"agent_name": agent.name, "case_id": self.current_case_id}
        )
        callback_context.custom_data["trace_start_time"] = time.time()

    async def after_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Log agent completion event."""
        start_time = callback_context.custom_data.get("trace_start_time", time.time())
        duration = (time.time() - start_time) * 1000

        event = self._add_trace_event(
            "agent_completed",
            agent_name=agent.name,
            details={"duration_ms": round(duration, 2)}
        )
        self.logger.info(
            f"Agent completed: {agent.name} ({duration:.2f}ms)",
            extra={"agent_name": agent.name, "duration": duration}
        )

    async def before_tool_callback(
        self, *, callback_context: CallbackContext
    ) -> None:
        """Log tool start event."""
        tool_name = callback_context.tool_name or "unknown"
        tool_args = callback_context.tool_args or {}

        event = self._add_trace_event(
            "tool_started",
            tool_name=tool_name,
            details={"arguments": self._safe_serialize(tool_args)}
        )
        self.logger.debug(
            f"Tool started: {tool_name}",
            extra={"tool_name": tool_name}
        )
        callback_context.custom_data["tool_start_time"] = time.time()

    async def after_tool_callback(
        self, *, callback_context: CallbackContext
    ) -> None:
        """Log tool completion event."""
        tool_name = callback_context.tool_name or "unknown"
        start_time = callback_context.custom_data.get("tool_start_time", time.time())
        duration = (time.time() - start_time) * 1000

        # Get tool result summary
        tool_result = callback_context.tool_result
        result_summary = self._summarize_result(tool_result)

        event = self._add_trace_event(
            "tool_completed",
            tool_name=tool_name,
            details={
                "duration_ms": round(duration, 2),
                "result_summary": result_summary
            }
        )
        self.logger.debug(
            f"Tool completed: {tool_name} ({duration:.2f}ms)",
            extra={"tool_name": tool_name, "duration": duration}
        )

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> None:
        """Log LLM request event."""
        event = self._add_trace_event(
            "llm_request",
            details={
                "model": getattr(llm_request, "model", "unknown"),
                "has_tools": bool(getattr(llm_request, "tools", []))
            }
        )
        self.logger.debug("LLM request sent")
        callback_context.custom_data["llm_start_time"] = time.time()

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> None:
        """Log LLM response event."""
        start_time = callback_context.custom_data.get("llm_start_time", time.time())
        duration = (time.time() - start_time) * 1000

        event = self._add_trace_event(
            "llm_response",
            details={
                "duration_ms": round(duration, 2),
                "has_content": bool(getattr(llm_response, "content", None))
            }
        )
        self.logger.debug(f"LLM response received ({duration:.2f}ms)")

    def _safe_serialize(self, obj: Any) -> Any:
        """Safely serialize object for logging."""
        try:
            if isinstance(obj, dict):
                return {k: self._safe_serialize(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [self._safe_serialize(v) for v in obj]
            elif isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            else:
                return str(obj)[:200]  # Truncate long strings
        except Exception:
            return "<serialization_error>"

    def _summarize_result(self, result: Any) -> str:
        """Create a summary of a tool result."""
        if result is None:
            return "null"
        if isinstance(result, dict):
            status = result.get("status", "unknown")
            return f"status={status}"
        return str(result)[:100]

    def get_trace(self) -> list[dict]:
        """Get the complete trace."""
        return self.trace.copy()

    def get_trace_summary(self) -> dict:
        """Get a summary of the trace."""
        events_by_type = {}
        for event in self.trace:
            event_type = event["event_type"]
            events_by_type[event_type] = events_by_type.get(event_type, 0) + 1

        return {
            "case_id": self.current_case_id,
            "total_events": len(self.trace),
            "events_by_type": events_by_type,
            "first_event": self.trace[0]["timestamp"] if self.trace else None,
            "last_event": self.trace[-1]["timestamp"] if self.trace else None
        }

    def reset(self) -> None:
        """Reset the trace for a new case."""
        self.trace = []
        self._sequence = 0
        self.current_case_id = None


# ─────────────────────────────────────────────────────────────────────────────
# Metrics Collection Plugin
# ─────────────────────────────────────────────────────────────────────────────

class MetricsPlugin(BasePlugin):
    """
    Plugin for collecting performance and usage metrics.

    Tracks:
    - Agent invocation counts and durations
    - Tool usage frequency and performance
    - LLM call counts
    - Error rates

    Usage:
        >>> plugin = MetricsPlugin()
        >>> runner = InMemoryRunner(agent=agent, plugins=[plugin])
        >>> await runner.run("Query")
        >>> print(plugin.get_metrics())
    """

    def __init__(self):
        super().__init__(name="metrics")
        self.logger = get_logger("terraproof.metrics")

        # Counters
        self.agent_invocations: int = 0
        self.tool_calls: int = 0
        self.llm_requests: int = 0
        self.errors: int = 0

        # Timing
        self.agent_durations: list[float] = []
        self.tool_durations: list[float] = []
        self.llm_durations: list[float] = []

        # Tool usage
        self.tool_usage: dict[str, int] = {}

        # Agent usage
        self.agent_usage: dict[str, int] = {}

    async def before_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Count agent invocation."""
        self.agent_invocations += 1
        self.agent_usage[agent.name] = self.agent_usage.get(agent.name, 0) + 1
        callback_context.custom_data["metrics_agent_start"] = time.time()

    async def after_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Record agent duration."""
        start = callback_context.custom_data.get("metrics_agent_start")
        if start:
            duration = (time.time() - start) * 1000
            self.agent_durations.append(duration)

    async def before_tool_callback(
        self, *, callback_context: CallbackContext
    ) -> None:
        """Count tool call."""
        self.tool_calls += 1
        tool_name = callback_context.tool_name or "unknown"
        self.tool_usage[tool_name] = self.tool_usage.get(tool_name, 0) + 1
        callback_context.custom_data["metrics_tool_start"] = time.time()

    async def after_tool_callback(
        self, *, callback_context: CallbackContext
    ) -> None:
        """Record tool duration."""
        start = callback_context.custom_data.get("metrics_tool_start")
        if start:
            duration = (time.time() - start) * 1000
            self.tool_durations.append(duration)

    async def before_model_callback(
        self, *, callback_context: CallbackContext, llm_request: LlmRequest
    ) -> None:
        """Count LLM request."""
        self.llm_requests += 1
        callback_context.custom_data["metrics_llm_start"] = time.time()

    async def after_model_callback(
        self, *, callback_context: CallbackContext, llm_response: LlmResponse
    ) -> None:
        """Record LLM duration."""
        start = callback_context.custom_data.get("metrics_llm_start")
        if start:
            duration = (time.time() - start) * 1000
            self.llm_durations.append(duration)

    def record_error(self) -> None:
        """Record an error occurrence."""
        self.errors += 1

    def get_metrics(self) -> dict[str, Any]:
        """Get all collected metrics."""
        return {
            "counts": {
                "agent_invocations": self.agent_invocations,
                "tool_calls": self.tool_calls,
                "llm_requests": self.llm_requests,
                "errors": self.errors
            },
            "timing": {
                "avg_agent_duration_ms": self._avg(self.agent_durations),
                "avg_tool_duration_ms": self._avg(self.tool_durations),
                "avg_llm_duration_ms": self._avg(self.llm_durations),
                "total_agent_time_ms": sum(self.agent_durations),
                "total_tool_time_ms": sum(self.tool_durations),
                "total_llm_time_ms": sum(self.llm_durations)
            },
            "usage": {
                "tools": self.tool_usage.copy(),
                "agents": self.agent_usage.copy()
            }
        }

    def _avg(self, values: list[float]) -> float:
        """Calculate average of a list."""
        return round(sum(values) / len(values), 2) if values else 0.0

    def print_summary(self) -> None:
        """Print a formatted metrics summary."""
        metrics = self.get_metrics()

        print("\n" + "=" * 60)
        print("TerraProof Metrics Summary")
        print("=" * 60)

        print("\nCounts:")
        for key, value in metrics["counts"].items():
            print(f"  {key}: {value}")

        print("\nTiming:")
        for key, value in metrics["timing"].items():
            print(f"  {key}: {value:.2f}")

        print("\nTool Usage:")
        for tool, count in metrics["usage"]["tools"].items():
            print(f"  {tool}: {count} calls")

        print("\nAgent Usage:")
        for agent, count in metrics["usage"]["agents"].items():
            print(f"  {agent}: {count} invocations")

        print("=" * 60 + "\n")

    def reset(self) -> None:
        """Reset all metrics."""
        self.agent_invocations = 0
        self.tool_calls = 0
        self.llm_requests = 0
        self.errors = 0
        self.agent_durations = []
        self.tool_durations = []
        self.llm_durations = []
        self.tool_usage = {}
        self.agent_usage = {}


# ─────────────────────────────────────────────────────────────────────────────
# Case Context Plugin
# ─────────────────────────────────────────────────────────────────────────────

class CaseContextPlugin(BasePlugin):
    """
    Plugin for managing forensic case context across agent invocations.

    Maintains case state and provides context to all agents in the pipeline.

    Usage:
        >>> plugin = CaseContextPlugin(case_id="CASE-PLT-2024-001")
        >>> runner = InMemoryRunner(agent=agent, plugins=[plugin])
    """

    def __init__(self, case_id: Optional[str] = None):
        super().__init__(name="case_context")
        self.logger = get_logger("terraproof.context")
        self.case_id = case_id
        self.case_data: dict[str, Any] = {}
        self.pipeline_results: dict[str, Any] = {}
        self.current_stage: Optional[str] = None

    def set_case(self, case_id: str, **data) -> None:
        """Set the current case context."""
        self.case_id = case_id
        self.case_data = data
        self.pipeline_results = {}
        self.current_stage = None
        self.logger.info(f"Case context set: {case_id}")

    def set_stage(self, stage: str) -> None:
        """Set the current pipeline stage."""
        self.current_stage = stage
        self.logger.debug(f"Stage: {stage}")

    def record_stage_result(self, stage: str, result: Any) -> None:
        """Record a pipeline stage result."""
        self.pipeline_results[stage] = {
            "result": result,
            "timestamp": datetime.now().isoformat()
        }

    async def before_agent_callback(
        self, *, agent: BaseAgent, callback_context: CallbackContext
    ) -> None:
        """Inject case context into callback context."""
        callback_context.custom_data["case_id"] = self.case_id
        callback_context.custom_data["case_data"] = self.case_data
        callback_context.custom_data["pipeline_results"] = self.pipeline_results
        callback_context.custom_data["current_stage"] = self.current_stage

    def get_case_summary(self) -> dict[str, Any]:
        """Get a summary of the current case context."""
        return {
            "case_id": self.case_id,
            "current_stage": self.current_stage,
            "stages_completed": list(self.pipeline_results.keys()),
            "case_data": self.case_data
        }

    def reset(self) -> None:
        """Reset case context."""
        self.case_id = None
        self.case_data = {}
        self.pipeline_results = {}
        self.current_stage = None
