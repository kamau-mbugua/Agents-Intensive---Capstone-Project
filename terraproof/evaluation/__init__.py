"""
TerraProof Evaluation Module

Testing infrastructure for the TerraProof forensic system.

Components:
    - evaluation_helpers: Functions for creating and analyzing evalsets
    - test_agents: Pytest-based agent test cases
    - runner: Command-line evaluation runner
    - terraproof.evalset.json: ADK evaluation dataset
    - test_config.json: Evaluation configuration

Test Categories:
    - Unit Tests: Individual tool validation
    - Integration Tests: Agent pipeline validation
    - End-to-End Tests: Full case processing
    - Edge Case Tests: Malformed inputs, conflicts
    - Performance Tests: Response time benchmarks

Usage:
    # Run pytest tests
    >>> pytest terraproof/evaluation/test_agents.py -v

    # Use evaluation helpers
    >>> from terraproof.evaluation import create_evalset, create_eval_case
    >>> case = create_eval_case(
    ...     eval_id="test_clear_title",
    ...     user_query="Process parcel PLT-001",
    ...     expected_response="Verdict: CLEAR"
    ... )

    # Run evaluation runner
    >>> python -m terraproof.evaluation.runner --evalset terraproof.evalset.json
"""

from pathlib import Path

# Evaluation directory path
EVALUATION_DIR = Path(__file__).parent

# Data file paths
EVALSET_PATH = EVALUATION_DIR / "terraproof.evalset.json"
TEST_CONFIG_PATH = EVALUATION_DIR / "test_config.json"

# Evaluation helpers
from terraproof.evaluation.evaluation_helpers import (
    create_evalset,
    create_eval_case,
    save_evalset,
    load_evalset,
    create_test_config,
    save_test_config,
    run_evaluation,
    analyze_results,
    print_evaluation_summary,
    calculate_score_indicator,
    create_terraproof_test_case,
)

# Evaluation runner
from terraproof.evaluation.runner import EvaluationRunner

__all__ = [
    # Paths
    "EVALUATION_DIR",
    "EVALSET_PATH",
    "TEST_CONFIG_PATH",
    # Evalset creation
    "create_evalset",
    "create_eval_case",
    "save_evalset",
    "load_evalset",
    # Configuration
    "create_test_config",
    "save_test_config",
    # Execution
    "run_evaluation",
    "EvaluationRunner",
    # Analysis
    "analyze_results",
    "print_evaluation_summary",
    "calculate_score_indicator",
    # TerraProof-specific
    "create_terraproof_test_case",
]
