"""
TerraProof Evaluation Helpers

Helper functions for creating, running, and analyzing agent evaluations.

Features:
    - Evalset creation and management
    - Test case generation with expected outcomes
    - Result analysis and reporting
    - Threshold-based pass/fail determination

Usage:
    >>> from terraproof.evaluation.evaluation_helpers import (
    ...     create_evalset, create_eval_case, analyze_results
    ... )
    >>> case = create_eval_case(
    ...     eval_id="test_clear_title",
    ...     user_query="Process case CASE-001 with clear title",
    ...     expected_response="Verdict: CLEAR, Confidence: 95%",
    ...     expected_tools=[{"name": "lookup_parcel", "args": {"parcel_id": "PLT-001"}}]
    ... )
"""

import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


# ─────────────────────────────────────────────────────────────────────────────
# Evalset Creation
# ─────────────────────────────────────────────────────────────────────────────

def create_evalset(
    eval_set_id: str,
    eval_cases: list[dict[str, Any]],
    description: str = ""
) -> dict[str, Any]:
    """
    Create an evalset structure for ADK evaluation.

    Args:
        eval_set_id: Unique identifier for the evalset
        eval_cases: List of evaluation cases
        description: Optional description of the evalset

    Returns:
        Dictionary containing the evalset structure

    Example:
        >>> evalset = create_evalset(
        ...     eval_set_id="terraproof_integration_suite",
        ...     eval_cases=[case1, case2, case3],
        ...     description="Full pipeline tests"
        ... )
    """
    evalset = {
        "eval_set_id": eval_set_id,
        "eval_cases": eval_cases,
    }
    if description:
        evalset["description"] = description
    return evalset


def create_eval_case(
    eval_id: str,
    user_query: str,
    expected_response: str,
    expected_tools: Optional[list[dict[str, Any]]] = None,
    risk_level: Optional[str] = None,
    tags: Optional[list[str]] = None
) -> dict[str, Any]:
    """
    Create a single evaluation case.

    Args:
        eval_id: Unique identifier for this test case
        user_query: The user's input query
        expected_response: The expected agent response
        expected_tools: Optional list of expected tool calls
        risk_level: Optional risk classification (CLEAR, LOW_RISK, etc.)
        tags: Optional list of tags for categorization

    Returns:
        Dictionary containing the evaluation case

    Example:
        >>> case = create_eval_case(
        ...     eval_id="test_boundary_dispute",
        ...     user_query="Process parcel PLT-2024-007",
        ...     expected_response="Verdict: HIGH_RISK due to boundary overlap",
        ...     expected_tools=[{"name": "validate_polygon", "args": {...}}],
        ...     risk_level="HIGH_RISK",
        ...     tags=["integration", "boundary"]
        ... )
    """
    conversation_turn = {
        "user_content": {"parts": [{"text": user_query}]},
        "final_response": {"parts": [{"text": expected_response}]},
    }

    if expected_tools:
        conversation_turn["intermediate_data"] = {"tool_uses": expected_tools}

    case = {
        "eval_id": eval_id,
        "conversation": [conversation_turn],
    }

    # Add metadata
    if risk_level:
        case["metadata"] = case.get("metadata", {})
        case["metadata"]["risk_level"] = risk_level
    if tags:
        case["metadata"] = case.get("metadata", {})
        case["metadata"]["tags"] = tags

    return case


def save_evalset(evalset: dict[str, Any], file_path: str) -> None:
    """
    Save evalset to a JSON file.

    Args:
        evalset: The evalset dictionary
        file_path: Path to save the evalset file
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        json.dump(evalset, f, indent=2)


def load_evalset(file_path: str) -> dict[str, Any]:
    """
    Load evalset from a JSON file.

    Args:
        file_path: Path to the evalset file

    Returns:
        Dictionary containing the evalset
    """
    with open(file_path, "r") as f:
        return json.load(f)


# ─────────────────────────────────────────────────────────────────────────────
# Test Configuration
# ─────────────────────────────────────────────────────────────────────────────

def create_test_config(
    response_match_threshold: float = 0.8,
    tool_trajectory_threshold: float = 1.0,
    additional_criteria: Optional[dict[str, float]] = None
) -> dict[str, Any]:
    """
    Create a test configuration with pass/fail thresholds.

    Args:
        response_match_threshold: Minimum score for response matching (0.0-1.0)
        tool_trajectory_threshold: Minimum score for tool trajectory (0.0-1.0)
        additional_criteria: Optional additional threshold criteria

    Returns:
        Dictionary containing the test configuration
    """
    criteria = {
        "response_match_score": response_match_threshold,
        "tool_trajectory_avg_score": tool_trajectory_threshold,
    }

    if additional_criteria:
        criteria.update(additional_criteria)

    return {"criteria": criteria}


def save_test_config(config: dict[str, Any], file_path: str) -> None:
    """
    Save test configuration to a JSON file.

    Args:
        config: The test configuration dictionary
        file_path: Path to save the config file
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w") as f:
        json.dump(config, f, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# Evaluation Running
# ─────────────────────────────────────────────────────────────────────────────

def run_evaluation(
    agent_dir: str,
    evalset_file: str,
    config_file: Optional[str] = None,
    print_detailed: bool = True,
    timeout: int = 300
) -> subprocess.CompletedProcess:
    """
    Run evaluation using adk eval CLI.

    Args:
        agent_dir: Path to the agent directory
        evalset_file: Path to the evalset file
        config_file: Optional path to test config file
        print_detailed: Whether to print detailed results
        timeout: Timeout in seconds for the evaluation

    Returns:
        subprocess.CompletedProcess with evaluation results
    """
    cmd = ["adk", "eval", agent_dir, evalset_file]

    if config_file:
        cmd.extend(["--config_file_path", config_file])

    if print_detailed:
        cmd.append("--print_detailed_results")

    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


# ─────────────────────────────────────────────────────────────────────────────
# Results Analysis
# ─────────────────────────────────────────────────────────────────────────────

def analyze_results(results: dict[str, Any]) -> dict[str, Any]:
    """
    Analyze evaluation results and compute statistics.

    Args:
        results: Dictionary containing evaluation results

    Returns:
        Dictionary containing analysis with pass/fail counts and scores
    """
    analysis = {
        "total_cases": len(results.get("eval_cases", [])),
        "passed": 0,
        "failed": 0,
        "failures": [],
        "avg_response_score": 0.0,
        "avg_tool_score": 0.0,
        "by_risk_level": {},
        "timestamp": datetime.now().isoformat(),
    }

    response_scores = []
    tool_scores = []

    for case in results.get("eval_cases", []):
        eval_id = case.get("eval_id", "unknown")
        passed = case.get("pass", False)

        # Extract risk level from metadata
        risk_level = case.get("metadata", {}).get("risk_level", "UNKNOWN")
        if risk_level not in analysis["by_risk_level"]:
            analysis["by_risk_level"][risk_level] = {"passed": 0, "failed": 0}

        if passed:
            analysis["passed"] += 1
            analysis["by_risk_level"][risk_level]["passed"] += 1
        else:
            analysis["failed"] += 1
            analysis["by_risk_level"][risk_level]["failed"] += 1

            # Extract failure details
            conversation = case.get("conversation", [{}])
            metrics = conversation[0].get("metrics", {}) if conversation else {}
            analysis["failures"].append({
                "eval_id": eval_id,
                "risk_level": risk_level,
                "response_score": metrics.get("response_match_score", 0.0),
                "tool_score": metrics.get("tool_trajectory_avg_score", 0.0),
            })

        # Collect scores
        conversation = case.get("conversation", [{}])
        metrics = conversation[0].get("metrics", {}) if conversation else {}
        response_scores.append(metrics.get("response_match_score", 0.0))
        tool_scores.append(metrics.get("tool_trajectory_avg_score", 0.0))

    # Calculate averages
    if response_scores:
        analysis["avg_response_score"] = sum(response_scores) / len(response_scores)
    if tool_scores:
        analysis["avg_tool_score"] = sum(tool_scores) / len(tool_scores)

    # Calculate pass rate
    if analysis["total_cases"] > 0:
        analysis["pass_rate"] = analysis["passed"] / analysis["total_cases"]
    else:
        analysis["pass_rate"] = 0.0

    return analysis


def print_evaluation_summary(
    analysis: dict[str, Any],
    config: Optional[dict[str, Any]] = None
) -> None:
    """
    Print a formatted summary of evaluation results.

    Args:
        analysis: Analysis dictionary from analyze_results()
        config: Optional test configuration for threshold display
    """
    print("\n" + "=" * 70)
    print("📊 TERRAPROOF EVALUATION SUMMARY")
    print("=" * 70)
    print()

    # Overall results
    total = analysis["total_cases"]
    passed = analysis["passed"]
    failed = analysis["failed"]
    pass_rate = analysis.get("pass_rate", 0) * 100

    print(f"Total Test Cases: {total}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print(f"Pass Rate: {pass_rate:.1f}%")
    print()

    # Average scores
    print(f"Average Response Match Score: {analysis['avg_response_score']:.3f}")
    print(f"Average Tool Trajectory Score: {analysis['avg_tool_score']:.3f}")
    print()

    # Results by risk level
    if analysis["by_risk_level"]:
        print("Results by Risk Level:")
        for level, counts in analysis["by_risk_level"].items():
            total_level = counts["passed"] + counts["failed"]
            rate = (counts["passed"] / total_level * 100) if total_level > 0 else 0
            print(f"  {level}: {counts['passed']}/{total_level} passed ({rate:.0f}%)")
        print()

    # Thresholds (if config provided)
    if config:
        criteria = config.get("criteria", {})
        print("Configured Thresholds:")
        print(f"  response_match_score: {criteria.get('response_match_score', 'N/A')}")
        print(f"  tool_trajectory_avg_score: {criteria.get('tool_trajectory_avg_score', 'N/A')}")
        print()

    # Failures detail
    if analysis["failures"]:
        print("Failed Test Cases:")
        for failure in analysis["failures"]:
            print(f"  • {failure['eval_id']} ({failure['risk_level']})")
            print(f"    Response Score: {failure['response_score']:.3f}")
            print(f"    Tool Score: {failure['tool_score']:.3f}")
        print()

    print("=" * 70)


def calculate_score_indicator(score: float, threshold: float) -> str:
    """
    Determine status indicator for a score.

    Args:
        score: The actual score
        threshold: The threshold for passing

    Returns:
        String with status indicator (✅, ⚠️, ❌)
    """
    if score >= threshold:
        return "✅"
    elif score >= threshold * 0.8:
        return "⚠️"
    else:
        return "❌"


# ─────────────────────────────────────────────────────────────────────────────
# TerraProof-Specific Test Case Generators
# ─────────────────────────────────────────────────────────────────────────────

def create_terraproof_test_case(
    parcel_id: str,
    risk_level: str,
    expected_verdict: str,
    expected_confidence: float,
    deed_text: Optional[str] = None,
    polygon: Optional[dict] = None,
    expected_tools: Optional[list[str]] = None
) -> dict[str, Any]:
    """
    Create a TerraProof-specific evaluation case.

    Args:
        parcel_id: The parcel ID to test
        risk_level: Expected risk level (CLEAR, LOW_RISK, MEDIUM_RISK, HIGH_RISK, CRITICAL)
        expected_verdict: Expected verdict text
        expected_confidence: Expected confidence score (0.0-1.0)
        deed_text: Optional deed text to process
        polygon: Optional GeoJSON polygon to validate
        expected_tools: Optional list of expected tool names

    Returns:
        Evaluation case dictionary
    """
    # Build user query based on inputs
    query_parts = [f"Process case for parcel {parcel_id}"]
    if deed_text:
        query_parts.append(f"with deed text: {deed_text[:100]}...")
    if polygon:
        query_parts.append("and validate boundary polygon")

    user_query = " ".join(query_parts)

    # Build expected response
    expected_response = f"Verdict: {expected_verdict}, Confidence: {expected_confidence * 100:.0f}%, Risk Level: {risk_level}"

    # Build expected tools if specified
    tools = None
    if expected_tools:
        tools = [{"name": tool, "args": {}} for tool in expected_tools]

    return create_eval_case(
        eval_id=f"test_{parcel_id.lower().replace('-', '_')}_{risk_level.lower()}",
        user_query=user_query,
        expected_response=expected_response,
        expected_tools=tools,
        risk_level=risk_level,
        tags=["terraproof", risk_level.lower()]
    )
