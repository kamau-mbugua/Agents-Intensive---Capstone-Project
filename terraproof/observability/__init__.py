"""
TerraProof Observability Module

Logging, tracing, metrics, and debugging utilities for the TerraProof system.

Components:
    - Logging: Structured logging with forensic formatters
    - Plugins: Custom ADK plugins for tracing and metrics
    - Debug: Development utilities for testing and inspection

Usage:
    >>> from terraproof.observability import setup_logging, ForensicTracePlugin
    >>> setup_logging(level="DEBUG", log_file="terraproof.log")
    >>>
    >>> from google.adk.runners import InMemoryRunner
    >>> runner = InMemoryRunner(agent=agent, plugins=[ForensicTracePlugin()])
"""

# Logging configuration
from terraproof.observability.logging_config import (
    setup_logging,
    get_logger,
    get_case_logger,
    cleanup_logs,
    print_log_summary,
    JSONFormatter,
    ForensicFormatter,
    CaseLogAdapter,
)

# Custom plugins
from terraproof.observability.plugins import (
    ForensicTracePlugin,
    MetricsPlugin,
    CaseContextPlugin,
    AgentMetrics,
    CaseMetrics,
)

# Debug utilities
from terraproof.observability.debug import (
    inspect_agent,
    validate_agent,
    test_tool,
    test_tool_batch,
    debug_pipeline_step,
    trace_function,
    DebugSession,
    pp,
    show_diff,
)

__all__ = [
    # Logging
    "setup_logging",
    "get_logger",
    "get_case_logger",
    "cleanup_logs",
    "print_log_summary",
    "JSONFormatter",
    "ForensicFormatter",
    "CaseLogAdapter",
    # Plugins
    "ForensicTracePlugin",
    "MetricsPlugin",
    "CaseContextPlugin",
    "AgentMetrics",
    "CaseMetrics",
    # Debug
    "inspect_agent",
    "validate_agent",
    "test_tool",
    "test_tool_batch",
    "debug_pipeline_step",
    "trace_function",
    "DebugSession",
    "pp",
    "show_diff",
]
