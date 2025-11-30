"""
TerraProof Batch Processing Example

Demonstrates processing multiple cases in batch mode.

Usage:
    python examples/batch_processing.py
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from terraproof.main import TerraProofRunner
from terraproof.data import TEST_CASES_PATH


async def main():
    """Run batch processing example."""
    print("\n" + "=" * 60)
    print("TerraProof Batch Processing Example")
    print("=" * 60 + "\n")

    # Initialize runner
    runner = TerraProofRunner(verbose=True)
    await runner.initialize()

    # Load test cases
    if TEST_CASES_PATH.exists():
        with open(TEST_CASES_PATH) as f:
            test_data = json.load(f)
        cases = test_data.get("test_cases", [])[:5]  # Process first 5
    else:
        # Create sample cases
        cases = [
            {"parcel_id": "PLT-2024-001", "expected_verdict": {"risk_level": "CLEAR"}},
            {"parcel_id": "PLT-2024-002", "expected_verdict": {"risk_level": "CLEAR"}},
            {"parcel_id": "PLT-2024-003", "expected_verdict": {"risk_level": "LOW_RISK"}},
        ]

    print(f"Processing {len(cases)} cases...\n")

    results = []
    for i, case in enumerate(cases, 1):
        parcel_id = case.get("parcel_id", f"SAMPLE-{i}")
        expected = case.get("expected_verdict", {}).get("risk_level", "UNKNOWN")

        print(f"[{i}/{len(cases)}] Processing {parcel_id} (expected: {expected})")

        result = await runner.process_case(
            parcel_id=parcel_id,
            deed_content=case.get("deed_text"),
            polygon=case.get("polygon")
        )

        results.append({
            "parcel_id": parcel_id,
            "expected": expected,
            "actual": result.get("verdict", "ERROR"),
            "confidence": result.get("confidence", 0),
            "status": result.get("status"),
        })

        # Compare results
        match = "✅" if result.get("verdict") == expected else "⚠️"
        print(f"   {match} Actual: {result.get('verdict')} ({result.get('confidence', 0):.0%})\n")

    # Summary
    print("\n" + "=" * 60)
    print("Batch Processing Summary")
    print("=" * 60)

    matches = sum(1 for r in results if r["expected"] == r["actual"])
    print(f"Total Cases: {len(results)}")
    print(f"Matches: {matches}/{len(results)}")
    print(f"Accuracy: {matches/len(results)*100:.0f}%")

    # Results by expected verdict
    print("\nResults by Expected Verdict:")
    for level in ["CLEAR", "LOW_RISK", "MEDIUM_RISK", "HIGH_RISK", "CRITICAL"]:
        level_results = [r for r in results if r["expected"] == level]
        if level_results:
            level_matches = sum(1 for r in level_results if r["expected"] == r["actual"])
            print(f"  {level}: {level_matches}/{len(level_results)}")

    print("\n" + "=" * 60 + "\n")

    # Save results
    output_path = Path("batch_results.json")
    output_path.write_text(json.dumps(results, indent=2))
    print(f"Results saved to: {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
