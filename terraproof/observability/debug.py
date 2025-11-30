"""
TerraProof Debug Utilities

Development utilities for debugging agents, tools, and pipelines.

Features:
    - Agent inspection and validation
    - Tool testing utilities
    - Pipeline debugging helpers
    - Interactive debugging support

Usage:
    >>> from terraproof.observability.debug import inspect_agent, test_tool
    >>> inspect_agent(orchestrator_agent)
    >>> result = test_tool(lookup_parcel, parcel_id="PLT-2024-001")
"""

import json
import asyncio
import traceback
from datetime import datetime
from typing import Any, Callable, Optional

from terraproof.observability.logging_config import get_logger, setup_logging


logger = get_logger("terraproof.debug")


# ─────────────────────────────────────────────────────────────────────────────
# Agent Inspection
# ─────────────────────────────────────────────────────────────────────────────

def inspect_agent(agent: Any, verbose: bool = False) -> dict[str, Any]:
    """
    Inspect an agent's configuration and capabilities.

    Args:
        agent: The agent to inspect
        verbose: Include full instruction text

    Returns:
        Dictionary with agent details

    Example:
        >>> from terraproof import orchestrator_agent
        >>> info = inspect_agent(orchestrator_agent)
        >>> print(info["tools"])
    """
    info = {
        "name": getattr(agent, "name", "unknown"),
        "type": type(agent).__name__,
        "description": getattr(agent, "description", ""),
        "has_tools": bool(getattr(agent, "tools", [])),
        "tool_count": len(getattr(agent, "tools", [])),
        "has_sub_agents": bool(getattr(agent, "sub_agents", [])),
        "sub_agent_count": len(getattr(agent, "sub_agents", [])),
        "output_key": getattr(agent, "output_key", None),
    }

    # Get tool names
    tools = getattr(agent, "tools", [])
    tool_names = []
    for tool in tools:
        if hasattr(tool, "__name__"):
            tool_names.append(tool.__name__)
        elif hasattr(tool, "agent"):
            tool_names.append(f"AgentTool({tool.agent.name})")
        else:
            tool_names.append(str(type(tool).__name__))
    info["tools"] = tool_names

    # Get sub-agent names
    sub_agents = getattr(agent, "sub_agents", [])
    info["sub_agents"] = [getattr(a, "name", "unknown") for a in sub_agents]

    # Get instruction if verbose
    if verbose:
        info["instruction"] = getattr(agent, "instruction", "")

    # Print formatted output
    print("\n" + "=" * 60)
    print(f"Agent Inspection: {info['name']}")
    print("=" * 60)
    print(f"Type: {info['type']}")
    print(f"Description: {info['description'][:80]}...")
    print(f"Output Key: {info['output_key']}")
    print(f"\nTools ({info['tool_count']}):")
    for tool in info["tools"]:
        print(f"  - {tool}")
    if info["sub_agents"]:
        print(f"\nSub-Agents ({info['sub_agent_count']}):")
        for sub in info["sub_agents"]:
            print(f"  - {sub}")
    print("=" * 60 + "\n")

    return info


def validate_agent(agent: Any) -> list[str]:
    """
    Validate an agent's configuration for common issues.

    Args:
        agent: The agent to validate

    Returns:
        List of validation warnings

    Example:
        >>> warnings = validate_agent(my_agent)
        >>> if warnings:
        ...     print("Issues found:", warnings)
    """
    warnings = []

    # Check name
    name = getattr(agent, "name", None)
    if not name:
        warnings.append("Agent has no name")

    # Check instruction
    instruction = getattr(agent, "instruction", None)
    if not instruction:
        warnings.append("Agent has no instruction")
    elif len(instruction) < 50:
        warnings.append("Agent instruction is very short (< 50 chars)")

    # Check tools
    tools = getattr(agent, "tools", [])
    if not tools and not getattr(agent, "sub_agents", []):
        warnings.append("Agent has no tools or sub-agents")

    # Check for duplicate tool names
    tool_names = []
    for tool in tools:
        if hasattr(tool, "__name__"):
            tool_names.append(tool.__name__)
    if len(tool_names) != len(set(tool_names)):
        warnings.append("Agent has duplicate tool names")

    # Print results
    print("\n" + "=" * 60)
    print(f"Agent Validation: {name or 'unnamed'}")
    print("=" * 60)
    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  ⚠️  {w}")
    else:
        print("✅ No issues found")
    print("=" * 60 + "\n")

    return warnings


# ─────────────────────────────────────────────────────────────────────────────
# Tool Testing
# ─────────────────────────────────────────────────────────────────────────────

def test_tool(
    tool: Callable,
    *args,
    print_result: bool = True,
    **kwargs
) -> dict[str, Any]:
    """
    Test a tool function with given arguments.

    Args:
        tool: The tool function to test
        *args: Positional arguments for the tool
        print_result: Whether to print the result
        **kwargs: Keyword arguments for the tool

    Returns:
        Dictionary with test results

    Example:
        >>> from terraproof.tools import lookup_parcel
        >>> result = test_tool(lookup_parcel, parcel_id="PLT-2024-001")
    """
    tool_name = getattr(tool, "__name__", str(tool))
    start_time = datetime.now()

    result = {
        "tool_name": tool_name,
        "args": args,
        "kwargs": kwargs,
        "start_time": start_time.isoformat(),
        "success": False,
        "output": None,
        "error": None,
        "duration_ms": 0
    }

    try:
        # Handle async tools
        if asyncio.iscoroutinefunction(tool):
            output = asyncio.run(tool(*args, **kwargs))
        else:
            output = tool(*args, **kwargs)

        result["success"] = True
        result["output"] = output

        # Check for ADK-style error in output
        if isinstance(output, dict) and output.get("status") == "error":
            result["success"] = False
            result["error"] = output.get("message", "Unknown error")

    except Exception as e:
        result["error"] = str(e)
        result["traceback"] = traceback.format_exc()

    end_time = datetime.now()
    result["duration_ms"] = (end_time - start_time).total_seconds() * 1000

    if print_result:
        print("\n" + "=" * 60)
        print(f"Tool Test: {tool_name}")
        print("=" * 60)
        print(f"Args: {args}")
        print(f"Kwargs: {kwargs}")
        print(f"Duration: {result['duration_ms']:.2f}ms")
        print(f"Success: {'✅' if result['success'] else '❌'}")
        if result["error"]:
            print(f"Error: {result['error']}")
        if result["output"]:
            output_str = json.dumps(result["output"], indent=2, default=str)
            if len(output_str) > 500:
                output_str = output_str[:500] + "..."
            print(f"Output:\n{output_str}")
        print("=" * 60 + "\n")

    return result


def test_tool_batch(
    tool: Callable,
    test_cases: list[dict],
    print_results: bool = True
) -> list[dict]:
    """
    Test a tool with multiple test cases.

    Args:
        tool: The tool function to test
        test_cases: List of dicts with 'args' and 'kwargs'
        print_results: Whether to print results

    Returns:
        List of test results

    Example:
        >>> cases = [
        ...     {"kwargs": {"parcel_id": "PLT-2024-001"}},
        ...     {"kwargs": {"parcel_id": "INVALID"}},
        ... ]
        >>> results = test_tool_batch(lookup_parcel, cases)
    """
    results = []
    tool_name = getattr(tool, "__name__", str(tool))

    print("\n" + "=" * 60)
    print(f"Batch Tool Test: {tool_name}")
    print(f"Test Cases: {len(test_cases)}")
    print("=" * 60 + "\n")

    for i, case in enumerate(test_cases, 1):
        args = case.get("args", ())
        kwargs = case.get("kwargs", {})

        print(f"--- Case {i}/{len(test_cases)} ---")
        result = test_tool(tool, *args, print_result=print_results, **kwargs)
        results.append(result)

    # Summary
    success_count = sum(1 for r in results if r["success"])
    print("\n" + "=" * 60)
    print(f"Batch Summary: {success_count}/{len(results)} passed")
    print("=" * 60 + "\n")

    return results


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline Debugging
# ─────────────────────────────────────────────────────────────────────────────

def debug_pipeline_step(
    step_name: str,
    input_data: Any,
    output_data: Any,
    duration_ms: Optional[float] = None
) -> None:
    """
    Log a pipeline step for debugging.

    Args:
        step_name: Name of the pipeline step
        input_data: Input to the step
        output_data: Output from the step
        duration_ms: Step duration in milliseconds
    """
    print("\n" + "-" * 60)
    print(f"Pipeline Step: {step_name}")
    print("-" * 60)

    if duration_ms:
        print(f"Duration: {duration_ms:.2f}ms")

    print("\nInput:")
    input_str = json.dumps(input_data, indent=2, default=str)
    if len(input_str) > 300:
        input_str = input_str[:300] + "..."
    print(input_str)

    print("\nOutput:")
    output_str = json.dumps(output_data, indent=2, default=str)
    if len(output_str) > 300:
        output_str = output_str[:300] + "..."
    print(output_str)

    # Check for errors
    if isinstance(output_data, dict):
        status = output_data.get("status")
        if status == "error":
            print(f"\n⚠️  Step returned error: {output_data.get('message', 'Unknown')}")
        elif status == "success":
            print("\n✅ Step completed successfully")

    print("-" * 60)


def trace_function(func: Callable) -> Callable:
    """
    Decorator to trace function calls.

    Args:
        func: Function to trace

    Returns:
        Wrapped function with tracing

    Example:
        >>> @trace_function
        ... def my_tool(parcel_id):
        ...     return {"status": "success"}
    """
    def wrapper(*args, **kwargs):
        func_name = func.__name__
        logger.debug(f"CALL: {func_name}(args={args}, kwargs={kwargs})")

        start = datetime.now()
        try:
            result = func(*args, **kwargs)
            duration = (datetime.now() - start).total_seconds() * 1000
            logger.debug(f"RETURN: {func_name} -> {type(result).__name__} ({duration:.2f}ms)")
            return result
        except Exception as e:
            duration = (datetime.now() - start).total_seconds() * 1000
            logger.error(f"ERROR: {func_name} raised {type(e).__name__}: {e} ({duration:.2f}ms)")
            raise

    wrapper.__name__ = func.__name__
    wrapper.__doc__ = func.__doc__
    return wrapper


# ─────────────────────────────────────────────────────────────────────────────
# Debug Session Management
# ─────────────────────────────────────────────────────────────────────────────

class DebugSession:
    """
    Context manager for debug sessions with automatic logging setup.

    Usage:
        >>> with DebugSession("my_session", log_level="DEBUG") as session:
        ...     # Debug operations here
        ...     session.log("Processing started")
    """

    def __init__(
        self,
        name: str = "debug",
        log_level: str = "DEBUG",
        log_file: Optional[str] = None
    ):
        self.name = name
        self.log_level = log_level
        self.log_file = log_file or f"debug_{name}.log"
        self.start_time: Optional[datetime] = None
        self.events: list[dict] = []

    def __enter__(self):
        self.start_time = datetime.now()
        setup_logging(
            level=self.log_level,
            log_file=self.log_file,
            forensic_format=True
        )
        logger.info(f"Debug session started: {self.name}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        logger.info(f"Debug session ended: {self.name} ({duration:.2f}s)")

        if exc_type:
            logger.error(f"Session ended with error: {exc_val}")

        return False  # Don't suppress exceptions

    def log(self, message: str, level: str = "INFO", **context) -> None:
        """Log a message with context."""
        event = {
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "level": level,
            "context": context
        }
        self.events.append(event)
        getattr(logger, level.lower())(message, extra=context)

    def checkpoint(self, name: str, data: Any = None) -> None:
        """Create a named checkpoint in the session."""
        self.log(f"CHECKPOINT: {name}", data=data)

    def get_events(self) -> list[dict]:
        """Get all logged events."""
        return self.events.copy()


# ─────────────────────────────────────────────────────────────────────────────
# Quick Debug Helpers
# ─────────────────────────────────────────────────────────────────────────────

def pp(obj: Any, max_depth: int = 3) -> None:
    """
    Pretty print an object (shorthand for debugging).

    Args:
        obj: Object to print
        max_depth: Maximum nesting depth
    """
    try:
        output = json.dumps(obj, indent=2, default=str)
        print(output)
    except Exception:
        print(repr(obj))


def show_diff(before: dict, after: dict) -> None:
    """
    Show differences between two dictionaries.

    Args:
        before: Original dictionary
        after: Modified dictionary
    """
    print("\n" + "=" * 60)
    print("Dictionary Diff")
    print("=" * 60)

    all_keys = set(before.keys()) | set(after.keys())

    for key in sorted(all_keys):
        before_val = before.get(key)
        after_val = after.get(key)

        if key not in before:
            print(f"+ {key}: {after_val}")
        elif key not in after:
            print(f"- {key}: {before_val}")
        elif before_val != after_val:
            print(f"~ {key}: {before_val} -> {after_val}")

    print("=" * 60 + "\n")
