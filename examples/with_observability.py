"""
TerraProof Observability Example

Demonstrates using the observability features for debugging and monitoring.

Usage:
    python examples/with_observability.py
"""

import json
from pathlib import Path

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from terraproof.tools import (
    lookup_parcel,
    extract_text_from_deed,
    validate_polygon,
    calculate_conflict_score,
)
from terraproof.observability import (
    setup_logging,
    get_logger,
    get_case_logger,
    ForensicTracePlugin,
    MetricsPlugin,
    DebugSession,
    inspect_agent,
    test_tool,
    pp,
)


def demo_logging():
    """Demonstrate logging features."""
    print("\n" + "=" * 60)
    print("1. Logging Configuration")
    print("=" * 60 + "\n")

    # Setup with forensic formatting
    setup_logging(level="DEBUG", forensic_format=True)

    # Get loggers
    logger = get_logger("demo")
    case_logger = get_case_logger("demo", case_id="CASE-001")

    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    case_logger.info("This message has case context")

    print("\n✅ Logging configured with forensic format")


def demo_plugins():
    """Demonstrate plugin features."""
    print("\n" + "=" * 60)
    print("2. Trace and Metrics Plugins")
    print("=" * 60 + "\n")

    # Create plugins
    trace_plugin = ForensicTracePlugin()
    metrics_plugin = MetricsPlugin()

    print("ForensicTracePlugin:")
    print(f"  - Tracks agent execution events")
    print(f"  - Creates forensic evidence trail")
    print(f"  - Provides detailed timing information")

    print("\nMetricsPlugin:")
    print(f"  - Collects operation counts")
    print(f"  - Tracks timing statistics")
    print(f"  - Monitors token/resource usage")

    # Show empty metrics
    metrics = metrics_plugin.get_metrics()
    print(f"\nInitial metrics: {json.dumps(metrics, indent=2)}")

    print("\n✅ Plugins ready for agent integration")


def demo_debug_session():
    """Demonstrate debug session."""
    print("\n" + "=" * 60)
    print("3. Debug Session")
    print("=" * 60 + "\n")

    with DebugSession(name="demo_session", log_level="DEBUG") as session:
        session.log("Session started")

        # Run some operations
        result1 = lookup_parcel(parcel_id="PLT-2024-001")
        session.checkpoint("after_registry_lookup", data=result1.get("status"))

        result2 = calculate_conflict_score(evidence={"registry_match": True})
        session.checkpoint("after_scoring", data=result2.get("risk_level"))

        session.log("Session complete")

        # Get all events
        events = session.get_events()
        print(f"Captured {len(events)} events during session")

    print("\n✅ Debug session completed")


def demo_tool_testing():
    """Demonstrate tool testing utilities."""
    print("\n" + "=" * 60)
    print("4. Tool Testing")
    print("=" * 60 + "\n")

    # Test a single tool
    print("Testing lookup_parcel tool:")
    result = test_tool(lookup_parcel, parcel_id="PLT-2024-001")

    # Test with different inputs
    print("\nTesting with invalid input:")
    result = test_tool(lookup_parcel, parcel_id="INVALID-999")

    # Test polygon validation
    print("\nTesting validate_polygon tool:")
    polygon = {
        "type": "Polygon",
        "coordinates": [[
            [0, 0], [10, 0], [10, 10], [0, 10], [0, 0]
        ]]
    }
    result = test_tool(validate_polygon, geometry=polygon)

    print("\n✅ Tool testing complete")


def demo_agent_inspection():
    """Demonstrate agent inspection."""
    print("\n" + "=" * 60)
    print("5. Agent Inspection")
    print("=" * 60 + "\n")

    try:
        from terraproof import orchestrator_agent, ocr_agent

        # Inspect orchestrator
        print("Inspecting orchestrator_agent:")
        info = inspect_agent(orchestrator_agent, verbose=False)

        print("\nInspecting ocr_agent:")
        info = inspect_agent(ocr_agent, verbose=False)

        print("✅ Agent inspection complete")

    except ImportError:
        print("⚠️  Agents not available (Gemini API key may be required)")
        print("   Skipping agent inspection demo")


def demo_pretty_print():
    """Demonstrate pretty print utility."""
    print("\n" + "=" * 60)
    print("6. Pretty Print Utility")
    print("=" * 60 + "\n")

    sample_data = {
        "case_id": "CASE-001",
        "parcel_id": "PLT-2024-001",
        "verdict": "CLEAR",
        "confidence": 0.95,
        "evidence": {
            "registry_match": True,
            "boundary_valid": True,
            "conflicts": []
        }
    }

    print("Using pp() for formatted output:")
    pp(sample_data)

    print("\n✅ Pretty print demonstrated")


def main():
    """Run all observability demos."""
    print("\n" + "=" * 60)
    print("TerraProof Observability Demo")
    print("=" * 60)

    demo_logging()
    demo_plugins()
    demo_debug_session()
    demo_tool_testing()
    demo_agent_inspection()
    demo_pretty_print()

    print("\n" + "=" * 60)
    print("All Demos Complete!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
