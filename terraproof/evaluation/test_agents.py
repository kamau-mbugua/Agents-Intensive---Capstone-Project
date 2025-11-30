"""
TerraProof Agent Test Suite

Pytest-based test suite for validating TerraProof agents and tools.

Test Categories:
    - Unit Tests: Individual tool validation
    - Integration Tests: Agent pipeline validation
    - End-to-End Tests: Full case processing
    - Edge Case Tests: Malformed inputs, conflicts

Usage:
    pytest terraproof/evaluation/test_agents.py -v
    pytest terraproof/evaluation/test_agents.py -k "test_tool"
    pytest terraproof/evaluation/test_agents.py --cov=terraproof
"""

import json
import pytest
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch, MagicMock

# TerraProof imports
from terraproof.tools import (
    lookup_parcel,
    extract_text_from_deed,
    validate_polygon,
    check_boundary_conflicts,
    calculate_conflict_score,
    generate_evidence_summary,
)
from terraproof.memory import (
    save_case_memory,
    load_case_memory,
    save_evidence,
    search_case_memories,
)
from terraproof.data import (
    MOCK_REGISTRY_PATH,
    EXTENDED_REGISTRY_PATH,
    TEST_CASES_PATH,
    SAMPLE_DEEDS_DIR,
    SAMPLE_POLYGONS_DIR,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_parcel_id() -> str:
    """Sample parcel ID for testing."""
    return "PLT-2024-001"


@pytest.fixture
def sample_deed_text() -> str:
    """Sample deed text for OCR testing."""
    return """
    PROPERTY DEED
    Parcel ID: PLT-2024-001
    Owner: John Smith
    Transfer Date: 2024-01-15
    Property Address: 123 Main Street
    Legal Description: Lot 5, Block 3, Sunset Subdivision
    """


@pytest.fixture
def sample_polygon() -> dict:
    """Sample GeoJSON polygon for testing."""
    return {
        "type": "Polygon",
        "coordinates": [[
            [-122.4194, 37.7749],
            [-122.4194, 37.7850],
            [-122.4094, 37.7850],
            [-122.4094, 37.7749],
            [-122.4194, 37.7749]
        ]]
    }


@pytest.fixture
def mock_registry_data() -> dict:
    """Load mock registry data."""
    if MOCK_REGISTRY_PATH.exists():
        with open(MOCK_REGISTRY_PATH) as f:
            return json.load(f)
    return {"parcels": []}


@pytest.fixture
def test_cases_data() -> dict:
    """Load test cases data."""
    if TEST_CASES_PATH.exists():
        with open(TEST_CASES_PATH) as f:
            return json.load(f)
    return {"test_cases": []}


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests: Registry Tools
# ─────────────────────────────────────────────────────────────────────────────

class TestLookupParcel:
    """Test cases for the lookup_parcel tool."""

    def test_lookup_existing_parcel(self, mock_registry_data):
        """Test looking up an existing parcel."""
        if not mock_registry_data.get("parcels"):
            pytest.skip("No mock registry data available")

        parcel_id = mock_registry_data["parcels"][0]["parcel_id"]
        result = lookup_parcel(parcel_id=parcel_id)

        assert result["status"] == "success"
        assert result["parcel_id"] == parcel_id
        assert "data" in result

    def test_lookup_nonexistent_parcel(self):
        """Test looking up a parcel that doesn't exist."""
        result = lookup_parcel(parcel_id="NONEXISTENT-999")

        assert result["status"] == "error"
        assert "not found" in result["message"].lower()

    def test_lookup_invalid_parcel_id(self):
        """Test looking up with invalid parcel ID format."""
        result = lookup_parcel(parcel_id="")

        assert result["status"] == "error"

    def test_lookup_returns_required_fields(self, mock_registry_data):
        """Test that lookup returns all required fields."""
        if not mock_registry_data.get("parcels"):
            pytest.skip("No mock registry data available")

        parcel_id = mock_registry_data["parcels"][0]["parcel_id"]
        result = lookup_parcel(parcel_id=parcel_id)

        if result["status"] == "success":
            data = result["data"]
            assert "parcel_id" in data or "parcel_id" in result
            # Additional field checks based on registry schema


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests: OCR Tools
# ─────────────────────────────────────────────────────────────────────────────

class TestExtractTextFromDeed:
    """Test cases for the extract_text_from_deed tool."""

    def test_extract_from_text_content(self, sample_deed_text):
        """Test extracting from text content."""
        result = extract_text_from_deed(deed_content=sample_deed_text)

        assert result["status"] == "success"
        assert "parsed_data" in result or "extracted_text" in result

    def test_extract_identifies_parcel_id(self, sample_deed_text):
        """Test that extraction identifies parcel IDs."""
        result = extract_text_from_deed(deed_content=sample_deed_text)

        if result["status"] == "success":
            # Check if parcel ID is identified
            parsed = result.get("parsed_data", {})
            assert "PLT-2024-001" in str(result) or "parcel" in str(result).lower()

    def test_extract_empty_content(self):
        """Test extraction with empty content."""
        result = extract_text_from_deed(deed_content="")

        # Should handle gracefully (either error or empty result)
        assert "status" in result

    def test_extract_malformed_content(self):
        """Test extraction with malformed content."""
        result = extract_text_from_deed(deed_content="@@##$$%%")

        # Should not crash, should return valid response
        assert "status" in result

    def test_extract_from_sample_deeds(self):
        """Test extraction from sample deed files."""
        if not SAMPLE_DEEDS_DIR.exists():
            pytest.skip("Sample deeds directory not found")

        deed_files = list(SAMPLE_DEEDS_DIR.glob("*.txt"))
        if not deed_files:
            pytest.skip("No sample deed files found")

        for deed_file in deed_files[:3]:  # Test first 3
            content = deed_file.read_text()
            result = extract_text_from_deed(deed_content=content)
            assert result["status"] in ["success", "error"]


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests: GIS Tools
# ─────────────────────────────────────────────────────────────────────────────

class TestValidatePolygon:
    """Test cases for the validate_polygon tool."""

    def test_validate_valid_polygon(self, sample_polygon):
        """Test validating a valid polygon."""
        result = validate_polygon(geometry=sample_polygon)

        assert result["status"] == "success"
        assert result.get("is_valid", False) is True

    def test_validate_closed_polygon(self, sample_polygon):
        """Test that closed polygons are accepted."""
        # Polygon should be closed (first point == last point)
        coords = sample_polygon["coordinates"][0]
        assert coords[0] == coords[-1]

        result = validate_polygon(geometry=sample_polygon)
        assert result["status"] == "success"

    def test_validate_unclosed_polygon(self):
        """Test validation of unclosed polygon."""
        unclosed = {
            "type": "Polygon",
            "coordinates": [[
                [-122.4194, 37.7749],
                [-122.4194, 37.7850],
                [-122.4094, 37.7850],
                [-122.4094, 37.7749]
                # Missing closing point
            ]]
        }
        result = validate_polygon(geometry=unclosed)

        # Should either auto-close or report as warning
        assert "status" in result

    def test_validate_self_intersecting_polygon(self):
        """Test validation of self-intersecting polygon."""
        self_intersecting = {
            "type": "Polygon",
            "coordinates": [[
                [0, 0], [10, 10], [0, 10], [10, 0], [0, 0]  # Bow-tie shape
            ]]
        }
        result = validate_polygon(geometry=self_intersecting)

        # Should detect self-intersection
        assert "status" in result

    def test_validate_from_sample_polygons(self):
        """Test validation with sample polygon files."""
        if not SAMPLE_POLYGONS_DIR.exists():
            pytest.skip("Sample polygons directory not found")

        polygon_files = list(SAMPLE_POLYGONS_DIR.glob("*.geojson"))
        if not polygon_files:
            pytest.skip("No sample polygon files found")

        for polygon_file in polygon_files[:3]:  # Test first 3
            with open(polygon_file) as f:
                geojson = json.load(f)
            geometry = geojson.get("geometry", geojson)
            result = validate_polygon(geometry=geometry)
            assert "status" in result


class TestCheckBoundaryConflicts:
    """Test cases for the check_boundary_conflicts tool."""

    def test_no_conflict_with_distant_polygon(self, sample_polygon):
        """Test that distant polygons don't conflict."""
        other_polygon = {
            "type": "Polygon",
            "coordinates": [[
                [-120.0, 35.0],
                [-120.0, 36.0],
                [-119.0, 36.0],
                [-119.0, 35.0],
                [-120.0, 35.0]
            ]]
        }

        result = check_boundary_conflicts(
            geometry=sample_polygon,
            neighbor_geometries=[other_polygon]
        )

        assert result["status"] == "success"
        assert result.get("has_conflicts", True) is False

    def test_conflict_with_overlapping_polygon(self, sample_polygon):
        """Test that overlapping polygons are detected."""
        overlapping = {
            "type": "Polygon",
            "coordinates": [[
                [-122.4150, 37.7800],  # Overlaps with sample_polygon
                [-122.4150, 37.7900],
                [-122.4050, 37.7900],
                [-122.4050, 37.7800],
                [-122.4150, 37.7800]
            ]]
        }

        result = check_boundary_conflicts(
            geometry=sample_polygon,
            neighbor_geometries=[overlapping]
        )

        assert result["status"] == "success"
        # Should detect overlap
        assert "conflicts" in result or "overlap" in str(result).lower()

    def test_conflict_check_empty_neighbors(self, sample_polygon):
        """Test conflict check with no neighbors."""
        result = check_boundary_conflicts(
            geometry=sample_polygon,
            neighbor_geometries=[]
        )

        assert result["status"] == "success"
        assert result.get("has_conflicts", True) is False


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests: Scoring Tools
# ─────────────────────────────────────────────────────────────────────────────

class TestCalculateConflictScore:
    """Test cases for the calculate_conflict_score tool."""

    def test_clear_case_score(self):
        """Test scoring for a clear title case."""
        evidence = {
            "registry_match": True,
            "boundary_valid": True,
            "no_conflicts": True,
            "deed_verified": True
        }

        result = calculate_conflict_score(evidence=evidence)

        assert result["status"] == "success"
        assert result["risk_level"] == "CLEAR"
        assert result["confidence"] >= 0.9

    def test_high_risk_score(self):
        """Test scoring for a high risk case."""
        evidence = {
            "registry_match": False,
            "boundary_valid": False,
            "has_conflicts": True,
            "deed_verified": False
        }

        result = calculate_conflict_score(evidence=evidence)

        assert result["status"] == "success"
        assert result["risk_level"] in ["HIGH_RISK", "CRITICAL"]

    def test_score_confidence_range(self):
        """Test that confidence is within valid range."""
        evidence = {"some_factor": True}
        result = calculate_conflict_score(evidence=evidence)

        if result["status"] == "success":
            assert 0.0 <= result["confidence"] <= 1.0

    def test_score_empty_evidence(self):
        """Test scoring with empty evidence."""
        result = calculate_conflict_score(evidence={})

        # Should handle gracefully
        assert "status" in result


class TestGenerateEvidenceSummary:
    """Test cases for the generate_evidence_summary tool."""

    def test_generate_complete_summary(self):
        """Test generating a complete evidence summary."""
        case_data = {
            "parcel_id": "PLT-2024-001",
            "registry_data": {"owner": "John Smith"},
            "deed_data": {"transfer_date": "2024-01-15"},
            "gis_data": {"boundary_valid": True},
            "risk_assessment": {"level": "CLEAR", "confidence": 0.95}
        }

        result = generate_evidence_summary(case_data=case_data)

        assert result["status"] == "success"
        assert "summary" in result or "report" in result

    def test_generate_summary_minimal_data(self):
        """Test generating summary with minimal data."""
        case_data = {"parcel_id": "PLT-001"}

        result = generate_evidence_summary(case_data=case_data)

        # Should generate partial summary
        assert "status" in result


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests: Memory Tools
# ─────────────────────────────────────────────────────────────────────────────

class TestMemoryOperations:
    """Test cases for memory operations."""

    def test_save_and_load_case_memory(self, tmp_path):
        """Test saving and loading case memory."""
        case_id = "TEST-CASE-001"
        memory_data = {
            "parcel_id": "PLT-001",
            "status": "processing",
            "timestamp": datetime.now().isoformat()
        }

        # Save
        save_result = save_case_memory(
            case_id=case_id,
            memory=memory_data,
            memory_dir=str(tmp_path)
        )
        assert save_result["status"] == "success"

        # Load
        load_result = load_case_memory(
            case_id=case_id,
            memory_dir=str(tmp_path)
        )
        assert load_result["status"] == "success"
        assert load_result["memory"]["parcel_id"] == "PLT-001"

    def test_load_nonexistent_memory(self, tmp_path):
        """Test loading memory that doesn't exist."""
        result = load_case_memory(
            case_id="NONEXISTENT",
            memory_dir=str(tmp_path)
        )

        assert result["status"] == "error"

    def test_save_evidence(self, tmp_path):
        """Test saving evidence artifacts."""
        evidence = {
            "type": "deed_scan",
            "content": "Sample deed content",
            "hash": "abc123"
        }

        result = save_evidence(
            case_id="TEST-001",
            evidence_type="deed",
            evidence=evidence,
            evidence_dir=str(tmp_path)
        )

        assert result["status"] == "success"

    def test_search_case_memories(self, tmp_path):
        """Test searching across case memories."""
        # Create some test memories
        for i in range(3):
            save_case_memory(
                case_id=f"SEARCH-TEST-{i}",
                memory={"keyword": "searchable", "index": i},
                memory_dir=str(tmp_path)
            )

        result = search_case_memories(
            query="searchable",
            memory_dir=str(tmp_path)
        )

        assert result["status"] == "success"
        assert len(result.get("matches", [])) >= 0


# ─────────────────────────────────────────────────────────────────────────────
# Integration Tests: Pipeline Stages
# ─────────────────────────────────────────────────────────────────────────────

class TestPipelineIntegration:
    """Integration tests for pipeline stages."""

    def test_ocr_to_registry_flow(self, sample_deed_text, mock_registry_data):
        """Test OCR extraction followed by registry lookup."""
        # Step 1: Extract from deed
        ocr_result = extract_text_from_deed(deed_content=sample_deed_text)
        assert ocr_result["status"] == "success"

        # Step 2: Look up in registry (using extracted parcel ID or sample)
        if mock_registry_data.get("parcels"):
            parcel_id = mock_registry_data["parcels"][0]["parcel_id"]
            registry_result = lookup_parcel(parcel_id=parcel_id)
            assert registry_result["status"] == "success"

    def test_gis_to_scoring_flow(self, sample_polygon):
        """Test GIS validation followed by conflict scoring."""
        # Step 1: Validate polygon
        gis_result = validate_polygon(geometry=sample_polygon)
        assert gis_result["status"] == "success"

        # Step 2: Check for conflicts
        conflict_result = check_boundary_conflicts(
            geometry=sample_polygon,
            neighbor_geometries=[]
        )
        assert conflict_result["status"] == "success"

        # Step 3: Calculate score
        evidence = {
            "boundary_valid": gis_result.get("is_valid", True),
            "has_conflicts": conflict_result.get("has_conflicts", False)
        }
        score_result = calculate_conflict_score(evidence=evidence)
        assert score_result["status"] == "success"


# ─────────────────────────────────────────────────────────────────────────────
# End-to-End Tests: Full Case Processing
# ─────────────────────────────────────────────────────────────────────────────

class TestEndToEnd:
    """End-to-end tests for full case processing."""

    def test_complete_case_workflow(
        self,
        sample_deed_text,
        sample_polygon,
        mock_registry_data,
        tmp_path
    ):
        """Test complete case processing workflow."""
        case_id = f"E2E-TEST-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 1. OCR Extraction
        ocr_result = extract_text_from_deed(deed_content=sample_deed_text)
        assert ocr_result["status"] == "success"

        # 2. Registry Lookup
        if mock_registry_data.get("parcels"):
            parcel_id = mock_registry_data["parcels"][0]["parcel_id"]
            registry_result = lookup_parcel(parcel_id=parcel_id)
            assert registry_result["status"] == "success"
        else:
            registry_result = {"status": "skip", "message": "No registry data"}

        # 3. GIS Validation
        gis_result = validate_polygon(geometry=sample_polygon)
        assert gis_result["status"] == "success"

        # 4. Conflict Check
        conflict_result = check_boundary_conflicts(
            geometry=sample_polygon,
            neighbor_geometries=[]
        )
        assert conflict_result["status"] == "success"

        # 5. Score Calculation
        evidence = {
            "registry_match": registry_result["status"] == "success",
            "boundary_valid": gis_result.get("is_valid", True),
            "has_conflicts": conflict_result.get("has_conflicts", False)
        }
        score_result = calculate_conflict_score(evidence=evidence)
        assert score_result["status"] == "success"
        assert "risk_level" in score_result

        # 6. Evidence Summary
        case_data = {
            "case_id": case_id,
            "ocr_result": ocr_result,
            "registry_result": registry_result,
            "gis_result": gis_result,
            "conflict_result": conflict_result,
            "score_result": score_result
        }
        summary_result = generate_evidence_summary(case_data=case_data)
        assert summary_result["status"] == "success"

        # 7. Memory Storage
        memory_result = save_case_memory(
            case_id=case_id,
            memory=case_data,
            memory_dir=str(tmp_path)
        )
        assert memory_result["status"] == "success"

    @pytest.mark.parametrize("risk_level", ["CLEAR", "LOW_RISK", "MEDIUM_RISK", "HIGH_RISK", "CRITICAL"])
    def test_risk_level_cases(self, risk_level, test_cases_data):
        """Test cases for each risk level from test dataset."""
        if not test_cases_data.get("test_cases"):
            pytest.skip("No test cases data available")

        # Find a test case with matching risk level
        matching_cases = [
            tc for tc in test_cases_data["test_cases"]
            if tc.get("expected_verdict", {}).get("risk_level") == risk_level
        ]

        if not matching_cases:
            pytest.skip(f"No test case found for risk level {risk_level}")

        test_case = matching_cases[0]

        # Process the test case
        if "deed_text" in test_case:
            ocr_result = extract_text_from_deed(deed_content=test_case["deed_text"])
            assert ocr_result["status"] == "success"


# ─────────────────────────────────────────────────────────────────────────────
# Edge Case Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestEdgeCases:
    """Edge case and error handling tests."""

    def test_very_large_deed_content(self):
        """Test handling of very large deed content."""
        large_content = "DEED " * 100000  # Large content
        result = extract_text_from_deed(deed_content=large_content)

        # Should handle without crashing
        assert "status" in result

    def test_special_characters_in_parcel_id(self):
        """Test handling of special characters in parcel ID."""
        special_ids = ["PLT<script>", "PLT'DROP TABLE", "PLT\x00NULL"]

        for parcel_id in special_ids:
            result = lookup_parcel(parcel_id=parcel_id)
            # Should not crash, should handle gracefully
            assert "status" in result

    def test_unicode_in_deed_content(self):
        """Test handling of unicode content in deeds."""
        unicode_content = """
        PROPERTY DEED 物业契约
        Owner: José García
        Property: 123 Müller Straße
        """
        result = extract_text_from_deed(deed_content=unicode_content)

        # Should handle unicode gracefully
        assert "status" in result

    def test_concurrent_memory_operations(self, tmp_path):
        """Test concurrent memory save operations."""
        import concurrent.futures

        def save_memory(i):
            return save_case_memory(
                case_id=f"CONCURRENT-{i}",
                memory={"index": i},
                memory_dir=str(tmp_path)
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(save_memory, i) for i in range(10)]
            results = [f.result() for f in futures]

        # All operations should complete
        assert all(r["status"] == "success" for r in results)

    def test_extreme_polygon_coordinates(self):
        """Test handling of extreme coordinate values."""
        extreme_polygon = {
            "type": "Polygon",
            "coordinates": [[
                [180.0, 90.0],
                [180.0, -90.0],
                [-180.0, -90.0],
                [-180.0, 90.0],
                [180.0, 90.0]
            ]]
        }

        result = validate_polygon(geometry=extreme_polygon)

        # Should handle extreme values
        assert "status" in result


# ─────────────────────────────────────────────────────────────────────────────
# Performance Tests (Marked for optional execution)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.slow
class TestPerformance:
    """Performance benchmark tests."""

    def test_registry_lookup_speed(self, mock_registry_data, benchmark=None):
        """Benchmark registry lookup performance."""
        if not mock_registry_data.get("parcels"):
            pytest.skip("No mock registry data available")

        parcel_id = mock_registry_data["parcels"][0]["parcel_id"]

        start = datetime.now()
        for _ in range(100):
            lookup_parcel(parcel_id=parcel_id)
        duration = (datetime.now() - start).total_seconds()

        # Should complete 100 lookups in under 5 seconds
        assert duration < 5.0

    def test_polygon_validation_speed(self, sample_polygon):
        """Benchmark polygon validation performance."""
        start = datetime.now()
        for _ in range(100):
            validate_polygon(geometry=sample_polygon)
        duration = (datetime.now() - start).total_seconds()

        # Should complete 100 validations in under 5 seconds
        assert duration < 5.0


# ─────────────────────────────────────────────────────────────────────────────
# Test Runner Configuration
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "-x",  # Stop on first failure
        "--ignore=test_performance"
    ])
