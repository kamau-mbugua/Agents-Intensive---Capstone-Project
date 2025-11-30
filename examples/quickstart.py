"""
TerraProof Quickstart Example

Demonstrates basic usage of the TerraProof system.

Usage:
    python examples/quickstart.py
"""

import asyncio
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
    generate_evidence_summary,
)
from terraproof.memory import save_case_memory, load_case_memory
from terraproof.observability import setup_logging, get_logger


def main():
    """Run quickstart example."""
    # Setup logging
    setup_logging(level="INFO", forensic_format=True)
    logger = get_logger("quickstart")

    print("\n" + "=" * 60)
    print("TerraProof Quickstart Example")
    print("=" * 60 + "\n")

    # Example 1: Registry Lookup
    print("1. Registry Lookup")
    print("-" * 40)
    result = lookup_parcel(parcel_id="PLT-2024-001")
    print(f"   Status: {result['status']}")
    if result['status'] == 'success':
        print(f"   Parcel: {result.get('parcel_id')}")
    print()

    # Example 2: OCR Extraction
    print("2. Deed Text Extraction")
    print("-" * 40)
    sample_deed = """
    PROPERTY DEED
    Parcel ID: PLT-2024-001
    Owner: John Smith
    Address: 123 Main Street
    Legal Description: Lot 5, Block 3, Sunset Subdivision
    Transfer Date: January 15, 2024
    """
    result = extract_text_from_deed(deed_content=sample_deed)
    print(f"   Status: {result['status']}")
    if result['status'] == 'success':
        print(f"   Extracted fields: {list(result.get('parsed_data', {}).keys())}")
    print()

    # Example 3: Polygon Validation
    print("3. Polygon Validation")
    print("-" * 40)
    polygon = {
        "type": "Polygon",
        "coordinates": [[
            [-122.4194, 37.7749],
            [-122.4194, 37.7850],
            [-122.4094, 37.7850],
            [-122.4094, 37.7749],
            [-122.4194, 37.7749]
        ]]
    }
    result = validate_polygon(geometry=polygon)
    print(f"   Status: {result['status']}")
    print(f"   Valid: {result.get('is_valid', 'N/A')}")
    print()

    # Example 4: Risk Scoring
    print("4. Risk Score Calculation")
    print("-" * 40)
    evidence = {
        "registry_match": True,
        "boundary_valid": True,
        "no_conflicts": True,
        "deed_verified": True
    }
    result = calculate_conflict_score(evidence=evidence)
    print(f"   Status: {result['status']}")
    print(f"   Risk Level: {result.get('risk_level', 'N/A')}")
    print(f"   Confidence: {result.get('confidence', 0):.0%}")
    print()

    # Example 5: Evidence Summary
    print("5. Evidence Summary")
    print("-" * 40)
    case_data = {
        "case_id": "QUICKSTART-001",
        "parcel_id": "PLT-2024-001",
        "verdict": "CLEAR",
        "confidence": 0.95
    }
    result = generate_evidence_summary(case_data=case_data)
    print(f"   Status: {result['status']}")
    if result.get('summary'):
        print(f"   Summary: {result['summary'][:100]}...")
    print()

    # Example 6: Memory Storage
    print("6. Case Memory Storage")
    print("-" * 40)
    case_memory = {
        "parcel_id": "PLT-2024-001",
        "status": "completed",
        "verdict": "CLEAR",
        "confidence": 0.95
    }
    result = save_case_memory(case_id="QUICKSTART-001", memory=case_memory)
    print(f"   Save Status: {result['status']}")

    load_result = load_case_memory(case_id="QUICKSTART-001")
    print(f"   Load Status: {load_result['status']}")
    print()

    print("=" * 60)
    print("Quickstart Complete!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
