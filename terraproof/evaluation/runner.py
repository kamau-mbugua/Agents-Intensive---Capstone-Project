"""
TerraProof Evaluation Runner

Command-line evaluation runner for TerraProof agents.

Features:
    - Run evalsets against agents
    - Custom test configuration support
    - Detailed result reporting
    - Coverage analysis
    - Performance metrics

Usage:
    python -m terraproof.evaluation.runner --evalset terraproof.evalset.json
    python -m terraproof.evaluation.runner --evalset terraproof.evalset.json --config test_config.json
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from terraproof.evaluation.evaluation_helpers import (
    load_evalset,
    analyze_results,
    print_evaluation_summary,
    create_test_config,
)
from terraproof.observability import get_logger, setup_logging


logger = get_logger("terraproof.evaluation.runner")


# ─────────────────────────────────────────────────────────────────────────────
# Evaluation Runner
# ─────────────────────────────────────────────────────────────────────────────

class EvaluationRunner:
    """
    Runner for TerraProof agent evaluations.

    Executes evaluation cases and collects metrics.
    """

    def __init__(
        self,
        evalset_path: str,
        config_path: Optional[str] = None,
        output_path: Optional[str] = None,
        verbose: bool = False
    ):
        """
        Initialize the evaluation runner.

        Args:
            evalset_path: Path to the evalset JSON file
            config_path: Optional path to test configuration
            output_path: Optional path for results output
            verbose: Enable verbose logging
        """
        self.evalset_path = Path(evalset_path)
        self.config_path = Path(config_path) if config_path else None
        self.output_path = Path(output_path) if output_path else None
        self.verbose = verbose

        # Load evalset
        self.evalset = load_evalset(str(self.evalset_path))

        # Load or create config
        if self.config_path and self.config_path.exists():
            with open(self.config_path) as f:
                self.config = json.load(f)
        else:
            self.config = create_test_config()

        # Results storage
        self.results = {
            "eval_set_id": self.evalset.get("eval_set_id", "unknown"),
            "timestamp": datetime.now().isoformat(),
            "config": self.config,
            "eval_cases": [],
            "summary": {}
        }

    async def run_single_case(self, eval_case: dict[str, Any]) -> dict[str, Any]:
        """
        Run a single evaluation case.

        Args:
            eval_case: The evaluation case to run

        Returns:
            Result dictionary with pass/fail status and metrics
        """
        eval_id = eval_case.get("eval_id", "unknown")
        start_time = datetime.now()

        if self.verbose:
            logger.info(f"Running eval case: {eval_id}")

        try:
            # Extract expected values
            conversation = eval_case.get("conversation", [{}])
            expected = conversation[0] if conversation else {}

            user_query = expected.get("user_content", {}).get("parts", [{}])[0].get("text", "")
            expected_response = expected.get("final_response", {}).get("parts", [{}])[0].get("text", "")
            expected_tools = expected.get("intermediate_data", {}).get("tool_uses", [])

            # Simulate agent execution (in real implementation, this would call the agent)
            actual_response, actual_tools = await self._execute_agent(user_query)

            # Calculate scores
            response_score = self._calculate_response_score(expected_response, actual_response)
            tool_score = self._calculate_tool_score(expected_tools, actual_tools)

            # Determine pass/fail
            criteria = self.config.get("criteria", {})
            response_threshold = criteria.get("response_match_score", 0.8)
            tool_threshold = criteria.get("tool_trajectory_avg_score", 1.0)

            passed = (response_score >= response_threshold and tool_score >= tool_threshold)

            duration = (datetime.now() - start_time).total_seconds() * 1000

            result = {
                "eval_id": eval_id,
                "pass": passed,
                "conversation": [{
                    "user_query": user_query,
                    "expected_response": expected_response,
                    "actual_response": actual_response,
                    "metrics": {
                        "response_match_score": response_score,
                        "tool_trajectory_avg_score": tool_score,
                        "duration_ms": duration
                    }
                }],
                "metadata": eval_case.get("metadata", {})
            }

            if self.verbose:
                status = "✅" if passed else "❌"
                logger.info(f"{status} {eval_id}: response={response_score:.2f}, tools={tool_score:.2f}")

            return result

        except Exception as e:
            logger.error(f"Error running eval case {eval_id}: {e}")
            return {
                "eval_id": eval_id,
                "pass": False,
                "error": str(e),
                "metadata": eval_case.get("metadata", {})
            }

    async def _execute_agent(self, query: str) -> tuple[str, list]:
        """
        Execute the agent with a query.

        In a real implementation, this would call the actual agent.
        For now, returns mock responses for testing the runner.

        Args:
            query: The user query

        Returns:
            Tuple of (response_text, tool_calls)
        """
        # Placeholder for actual agent execution
        # In production, this would use:
        # from google.adk.runners import InMemoryRunner
        # runner = InMemoryRunner(agent=orchestrator_agent)
        # result = await runner.run(query)

        # For now, return mock response
        return (
            f"Processed query: {query[:50]}...",
            [{"name": "lookup_parcel", "args": {}}]
        )

    def _calculate_response_score(self, expected: str, actual: str) -> float:
        """
        Calculate response similarity score.

        Uses simple word overlap for demonstration.
        In production, use semantic similarity models.
        """
        if not expected or not actual:
            return 0.0

        expected_words = set(expected.lower().split())
        actual_words = set(actual.lower().split())

        if not expected_words:
            return 0.0

        overlap = len(expected_words & actual_words)
        return overlap / len(expected_words)

    def _calculate_tool_score(self, expected: list, actual: list) -> float:
        """
        Calculate tool trajectory score.

        Compares expected and actual tool calls.
        """
        if not expected:
            return 1.0  # No tools expected, so perfect score

        if not actual:
            return 0.0  # Tools expected but none called

        expected_names = {t.get("name") for t in expected}
        actual_names = {t.get("name") for t in actual}

        if not expected_names:
            return 1.0

        overlap = len(expected_names & actual_names)
        return overlap / len(expected_names)

    async def run_all(self) -> dict[str, Any]:
        """
        Run all evaluation cases.

        Returns:
            Complete results dictionary
        """
        eval_cases = self.evalset.get("eval_cases", [])
        total = len(eval_cases)

        logger.info(f"Running {total} evaluation cases...")

        for i, eval_case in enumerate(eval_cases, 1):
            if self.verbose:
                logger.info(f"Progress: {i}/{total}")

            result = await self.run_single_case(eval_case)
            self.results["eval_cases"].append(result)

        # Analyze results
        self.results["summary"] = analyze_results(self.results)

        # Save results if output path specified
        if self.output_path:
            self._save_results()

        return self.results

    def _save_results(self) -> None:
        """Save results to output file."""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.output_path, "w") as f:
            json.dump(self.results, f, indent=2, default=str)

        logger.info(f"Results saved to: {self.output_path}")

    def print_summary(self) -> None:
        """Print evaluation summary."""
        print_evaluation_summary(
            self.results["summary"],
            self.config
        )


# ─────────────────────────────────────────────────────────────────────────────
# CLI Interface
# ─────────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="TerraProof Evaluation Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m terraproof.evaluation.runner --evalset terraproof.evalset.json
  python -m terraproof.evaluation.runner --evalset test.evalset.json --config test_config.json
  python -m terraproof.evaluation.runner --evalset test.evalset.json --output results.json -v
        """
    )

    parser.add_argument(
        "--evalset", "-e",
        required=True,
        help="Path to the evalset JSON file"
    )

    parser.add_argument(
        "--config", "-c",
        help="Path to test configuration JSON file"
    )

    parser.add_argument(
        "--output", "-o",
        help="Path to save results JSON file"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )

    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress output except for summary"
    )

    return parser.parse_args()


async def main_async(args: argparse.Namespace) -> int:
    """Async main function."""
    # Setup logging
    log_level = "DEBUG" if args.verbose else "INFO"
    if args.quiet:
        log_level = "WARNING"
    setup_logging(level=log_level)

    # Create runner
    runner = EvaluationRunner(
        evalset_path=args.evalset,
        config_path=args.config,
        output_path=args.output,
        verbose=args.verbose
    )

    # Run evaluation
    results = await runner.run_all()

    # Print summary
    if not args.quiet:
        runner.print_summary()

    # Return exit code based on results
    summary = results.get("summary", {})
    if summary.get("failed", 0) > 0:
        return 1
    return 0


def main() -> int:
    """Main entry point."""
    args = parse_args()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    sys.exit(main())
