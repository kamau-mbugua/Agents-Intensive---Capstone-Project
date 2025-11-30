"""
TerraProof Tools Module

Custom tool implementations for the TerraProof forensic system.

Tools:
    - ocr_tool: Document parsing and text extraction (pytesseract)
    - gis_tool: Geometry validation and spatial analysis (Shapely, PyProj)
    - registry_tool: Land registry lookup and fuzzy matching (rapidfuzz)

Each tool follows the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message

Example:
    >>> from terraproof.tools import extract_text_from_pdf, validate_polygon
    >>> result = extract_text_from_pdf("/path/to/deed.pdf")
    >>> if result["status"] == "success":
    ...     print(result["data"]["full_text"])
"""

# OCR Tools
from terraproof.tools.ocr_tool import (
    extract_text_from_image,
    extract_text_from_pdf,
    parse_deed_structure,
    process_deed_document,
)

# GIS Tools
from terraproof.tools.gis_tool import (
    validate_polygon,
    calculate_polygon_area,
    check_polygon_overlap,
    compare_geometries,
    load_geojson,
)

# Registry Tools
from terraproof.tools.registry_tool import (
    load_registry,
    lookup_parcel,
    fuzzy_match_parcel,
    lookup_owner_history,
    validate_against_registry,
    get_registry_stats,
)

# Scoring Tools (inline implementations for convenience)
from terraproof.tools.scoring_tool import (
    calculate_conflict_score,
    generate_evidence_summary,
)

# Alias functions for consistent API
def extract_text_from_deed(deed_content: str = "", file_path: str = "") -> dict:
    """
    Extract text from deed content or file.

    Convenience wrapper that handles both raw text and file paths.
    """
    if deed_content:
        return parse_deed_structure(deed_content)
    elif file_path:
        return process_deed_document(file_path)
    else:
        return {
            "status": "error",
            "error_type": "no_input",
            "message": "Either deed_content or file_path must be provided"
        }


def check_boundary_conflicts(geometry: dict, neighbor_geometries: list = None) -> dict:
    """
    Check for boundary conflicts with neighboring parcels.

    Alias for check_polygon_overlap with neighbor iteration.
    """
    if neighbor_geometries is None:
        neighbor_geometries = []

    conflicts = []
    for i, neighbor in enumerate(neighbor_geometries):
        result = check_polygon_overlap(geometry, neighbor)
        if result.get("status") == "success" and result.get("data", {}).get("overlaps", False):
            conflicts.append({
                "neighbor_index": i,
                "overlap_area": result["data"].get("overlap_area_sqm", 0),
                "overlap_percentage": result["data"].get("overlap_percentage", 0),
            })

    return {
        "status": "success",
        "has_conflicts": len(conflicts) > 0,
        "conflict_count": len(conflicts),
        "conflicts": conflicts,
        "message": f"Found {len(conflicts)} boundary conflict(s)" if conflicts else "No boundary conflicts detected"
    }


__all__ = [
    # OCR Tools
    "extract_text_from_image",
    "extract_text_from_pdf",
    "parse_deed_structure",
    "process_deed_document",
    "extract_text_from_deed",  # Convenience alias
    # GIS Tools
    "validate_polygon",
    "calculate_polygon_area",
    "check_polygon_overlap",
    "compare_geometries",
    "load_geojson",
    "check_boundary_conflicts",  # Convenience alias
    # Registry Tools
    "load_registry",
    "lookup_parcel",
    "fuzzy_match_parcel",
    "lookup_owner_history",
    "validate_against_registry",
    "get_registry_stats",
    # Scoring Tools
    "calculate_conflict_score",
    "generate_evidence_summary",
]
