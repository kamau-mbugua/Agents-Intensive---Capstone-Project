"""
TerraProof Registry Tool Module

Land registry lookup and fuzzy matching functions using RapidFuzz.

Tools:
    - lookup_parcel: Exact registry lookup by parcel ID
    - fuzzy_match_parcel: Fuzzy matching for parcel IDs
    - lookup_owner_history: Search registry by owner name
    - validate_against_registry: Comprehensive validation check

All tools follow the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# Fuzzy matching imports with graceful fallback
try:
    from rapidfuzz import fuzz, process
    RAPIDFUZZ_AVAILABLE = True
except ImportError:
    RAPIDFUZZ_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────────────────
# Registry Data Store
# ─────────────────────────────────────────────────────────────────────────────

# Default path to registry (extended registry includes PLT-2024-xxx and PLT-2025-xxx parcels)
DEFAULT_REGISTRY_PATH = Path(__file__).parent.parent / "data" / "extended_registry.json"

# In-memory cache
_registry_cache: Optional[dict] = None
_registry_path: Optional[Path] = None


def load_registry(registry_path: Optional[str] = None) -> dict[str, Any]:
    """
    Load registry data from JSON file.

    Args:
        registry_path: Path to registry JSON file (uses default if None)

    Returns:
        Dictionary with registry data or error
    """
    global _registry_cache, _registry_path

    path = Path(registry_path) if registry_path else DEFAULT_REGISTRY_PATH

    # Return cached if same path
    if _registry_cache is not None and _registry_path == path:
        return {
            "status": "success",
            "data": _registry_cache,
            "message": "Registry loaded from cache"
        }

    try:
        if not path.exists():
            # Return empty registry if file doesn't exist yet
            _registry_cache = {"parcels": [], "metadata": {"source": "empty"}}
            _registry_path = path
            return {
                "status": "success",
                "data": _registry_cache,
                "message": "Empty registry initialized (no file found)"
            }

        with open(path, 'r') as f:
            _registry_cache = json.load(f)
            _registry_path = path

        return {
            "status": "success",
            "data": _registry_cache,
            "message": f"Registry loaded: {len(_registry_cache.get('parcels', []))} parcels"
        }

    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "error_type": "invalid_json",
            "message": f"Invalid registry JSON: {str(e)}"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "load_failed",
            "message": f"Failed to load registry: {str(e)}"
        }


def get_registry_parcels(registry_path: Optional[str] = None) -> list[dict]:
    """Helper to get parcels list from registry."""
    result = load_registry(registry_path)
    if result["status"] == "success":
        return result["data"].get("parcels", [])
    return []


# ─────────────────────────────────────────────────────────────────────────────
# Registry Lookup Functions
# ─────────────────────────────────────────────────────────────────────────────

def lookup_parcel(
    parcel_id: str,
    registry_path: Optional[str] = None
) -> dict[str, Any]:
    """
    Lookup a parcel by exact ID match.

    Args:
        parcel_id: The parcel ID to search for
        registry_path: Optional path to registry file

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"found": bool, "record": dict or None}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not parcel_id or not parcel_id.strip():
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": "Parcel ID is required"
        }

    try:
        parcels = get_registry_parcels(registry_path)
        parcel_id_normalized = parcel_id.strip().upper()

        # Search for exact match
        for parcel in parcels:
            if parcel.get("parcel_id", "").upper() == parcel_id_normalized:
                return {
                    "status": "success",
                    "data": {
                        "found": True,
                        "record": parcel,
                        "match_type": "exact"
                    },
                    "message": f"Found exact match for parcel {parcel_id}"
                }

        return {
            "status": "success",
            "data": {
                "found": False,
                "record": None,
                "match_type": None,
                "searched_id": parcel_id_normalized,
                "registry_size": len(parcels)
            },
            "message": f"No exact match found for parcel {parcel_id}"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "lookup_failed",
            "message": f"Parcel lookup failed: {str(e)}"
        }


def fuzzy_match_parcel(
    parcel_id: str,
    threshold: float = 0.7,
    limit: int = 5,
    registry_path: Optional[str] = None
) -> dict[str, Any]:
    """
    Find parcels matching the given ID using fuzzy matching.

    Args:
        parcel_id: The parcel ID to search for
        threshold: Minimum similarity score (0.0-1.0, default 0.7)
        limit: Maximum number of matches to return
        registry_path: Optional path to registry file

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"matches": [{"parcel_id": str, "score": float, "record": dict}]}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not RAPIDFUZZ_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "RapidFuzz not installed. Run: pip install rapidfuzz"
        }

    if not parcel_id or not parcel_id.strip():
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": "Parcel ID is required"
        }

    try:
        parcels = get_registry_parcels(registry_path)
        parcel_id_normalized = parcel_id.strip().upper()

        if not parcels:
            return {
                "status": "success",
                "data": {
                    "matches": [],
                    "searched_id": parcel_id_normalized,
                    "threshold": threshold
                },
                "message": "Registry is empty"
            }

        # Create lookup dict
        parcel_ids = [p.get("parcel_id", "").upper() for p in parcels]
        id_to_record = {p.get("parcel_id", "").upper(): p for p in parcels}

        # Perform fuzzy matching
        matches = process.extract(
            parcel_id_normalized,
            parcel_ids,
            scorer=fuzz.ratio,
            limit=limit
        )

        # Filter by threshold and format results
        filtered_matches = []
        for match_id, score, _ in matches:
            normalized_score = score / 100.0  # Convert to 0-1 range
            if normalized_score >= threshold:
                filtered_matches.append({
                    "parcel_id": match_id,
                    "score": round(normalized_score, 3),
                    "record": id_to_record.get(match_id)
                })

        return {
            "status": "success",
            "data": {
                "matches": filtered_matches,
                "searched_id": parcel_id_normalized,
                "threshold": threshold,
                "total_matches": len(filtered_matches)
            },
            "message": f"Found {len(filtered_matches)} match(es) for '{parcel_id}'"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "fuzzy_match_failed",
            "message": f"Fuzzy matching failed: {str(e)}"
        }


def lookup_owner_history(
    owner_name: str,
    threshold: float = 0.8,
    registry_path: Optional[str] = None
) -> dict[str, Any]:
    """
    Search registry for parcels by owner name.

    Searches both current and historical owners using fuzzy matching.

    Args:
        owner_name: Owner name to search for
        threshold: Minimum similarity score (0.0-1.0, default 0.8)
        registry_path: Optional path to registry file

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"matches": [{"parcel_id": str, "owner": str, "match_score": float,
                     "ownership_type": str, "dates": dict}]}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not RAPIDFUZZ_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "RapidFuzz not installed. Run: pip install rapidfuzz"
        }

    if not owner_name or not owner_name.strip():
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": "Owner name is required"
        }

    try:
        parcels = get_registry_parcels(registry_path)
        owner_name_normalized = owner_name.strip().upper()

        matches = []

        for parcel in parcels:
            parcel_id = parcel.get("parcel_id", "")

            # Check current owner
            current_owner = parcel.get("owner", "")
            if current_owner:
                score = fuzz.ratio(owner_name_normalized, current_owner.upper()) / 100.0
                if score >= threshold:
                    matches.append({
                        "parcel_id": parcel_id,
                        "owner": current_owner,
                        "match_score": round(score, 3),
                        "ownership_type": "current",
                        "dates": {
                            "start": parcel.get("registration_date"),
                            "end": None
                        }
                    })

            # Check previous owners
            owner_history = parcel.get("owner_history", [])
            for hist in owner_history:
                prev_owner = hist.get("name", "")
                if prev_owner:
                    score = fuzz.ratio(owner_name_normalized, prev_owner.upper()) / 100.0
                    if score >= threshold:
                        matches.append({
                            "parcel_id": parcel_id,
                            "owner": prev_owner,
                            "match_score": round(score, 3),
                            "ownership_type": "previous",
                            "dates": {
                                "start": hist.get("start_date"),
                                "end": hist.get("end_date")
                            }
                        })

        # Sort by match score descending
        matches.sort(key=lambda x: x["match_score"], reverse=True)

        return {
            "status": "success",
            "data": {
                "matches": matches,
                "searched_name": owner_name,
                "threshold": threshold,
                "total_matches": len(matches)
            },
            "message": f"Found {len(matches)} ownership record(s) for '{owner_name}'"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "owner_lookup_failed",
            "message": f"Owner lookup failed: {str(e)}"
        }


def validate_against_registry(
    parcel_id: str,
    stated_area: Optional[float] = None,
    owner_name: Optional[str] = None,
    area_tolerance_percent: float = 5.0,
    registry_path: Optional[str] = None
) -> dict[str, Any]:
    """
    Comprehensive validation of claim against registry records.

    Validates:
    - Parcel ID existence
    - Owner name match
    - Area consistency

    Args:
        parcel_id: Parcel ID to validate
        stated_area: Claimed area in square meters (optional)
        owner_name: Claimed owner name (optional)
        area_tolerance_percent: Acceptable area difference percentage
        registry_path: Optional path to registry file

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"all_valid": bool, "parcel_exists": bool, "owner_matches": bool,
                     "area_matches": bool, "discrepancies": list, "registry_record": dict}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not parcel_id or not parcel_id.strip():
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": "Parcel ID is required"
        }

    try:
        discrepancies = []
        validation_results = {
            "parcel_exists": False,
            "owner_matches": None,  # None if not checked
            "area_matches": None,   # None if not checked
            "fuzzy_match_found": False
        }

        # Step 1: Look up parcel
        lookup_result = lookup_parcel(parcel_id, registry_path)

        if lookup_result["status"] == "error":
            return lookup_result

        record = None
        if lookup_result["data"]["found"]:
            validation_results["parcel_exists"] = True
            record = lookup_result["data"]["record"]
        else:
            # Try fuzzy match
            fuzzy_result = fuzzy_match_parcel(parcel_id, threshold=0.85, limit=1, registry_path=registry_path)
            if fuzzy_result["status"] == "success" and fuzzy_result["data"]["matches"]:
                best_match = fuzzy_result["data"]["matches"][0]
                validation_results["fuzzy_match_found"] = True
                validation_results["fuzzy_match_score"] = best_match["score"]
                record = best_match["record"]
                discrepancies.append(
                    f"Parcel ID not exact match. Closest: {best_match['parcel_id']} "
                    f"(similarity: {best_match['score']:.0%})"
                )
            else:
                discrepancies.append(f"Parcel ID '{parcel_id}' not found in registry")

        # Step 2: Validate owner if provided and record found
        if owner_name and record:
            registry_owner = record.get("owner", "")
            if RAPIDFUZZ_AVAILABLE and registry_owner:
                owner_score = fuzz.ratio(
                    owner_name.strip().upper(),
                    registry_owner.upper()
                ) / 100.0

                if owner_score >= 0.9:
                    validation_results["owner_matches"] = True
                elif owner_score >= 0.7:
                    validation_results["owner_matches"] = False
                    discrepancies.append(
                        f"Owner name partial match: '{owner_name}' vs registry '{registry_owner}' "
                        f"(similarity: {owner_score:.0%})"
                    )
                else:
                    validation_results["owner_matches"] = False
                    discrepancies.append(
                        f"Owner name mismatch: claimed '{owner_name}', registry shows '{registry_owner}'"
                    )
            else:
                # Simple comparison
                validation_results["owner_matches"] = (
                    owner_name.strip().upper() == registry_owner.upper()
                )
                if not validation_results["owner_matches"]:
                    discrepancies.append(
                        f"Owner name mismatch: claimed '{owner_name}', registry shows '{registry_owner}'"
                    )

        # Step 3: Validate area if provided and record found
        if stated_area is not None and record:
            registry_area = record.get("area_sqm")
            if registry_area is not None:
                area_diff = abs(stated_area - registry_area)
                area_diff_percent = (area_diff / registry_area) * 100 if registry_area > 0 else 100

                if area_diff_percent <= area_tolerance_percent:
                    validation_results["area_matches"] = True
                else:
                    validation_results["area_matches"] = False
                    discrepancies.append(
                        f"Area mismatch: claimed {stated_area:.2f} sqm, "
                        f"registry shows {registry_area:.2f} sqm "
                        f"(difference: {area_diff_percent:.1f}%)"
                    )

                validation_results["area_difference_percent"] = round(area_diff_percent, 2)

        # Determine overall validity
        checks_performed = []
        checks_passed = []

        checks_performed.append("parcel_exists")
        if validation_results["parcel_exists"] or validation_results["fuzzy_match_found"]:
            checks_passed.append("parcel_exists")

        if validation_results["owner_matches"] is not None:
            checks_performed.append("owner_matches")
            if validation_results["owner_matches"]:
                checks_passed.append("owner_matches")

        if validation_results["area_matches"] is not None:
            checks_performed.append("area_matches")
            if validation_results["area_matches"]:
                checks_passed.append("area_matches")

        all_valid = len(checks_passed) == len(checks_performed) and len(discrepancies) == 0

        # Calculate confidence score
        if checks_performed:
            validation_confidence = len(checks_passed) / len(checks_performed)
        else:
            validation_confidence = 0.0

        return {
            "status": "success",
            "data": {
                "all_valid": all_valid,
                **validation_results,
                "discrepancies": discrepancies,
                "checks_performed": checks_performed,
                "checks_passed": checks_passed,
                "validation_confidence": round(validation_confidence, 2),
                "registry_record": record
            },
            "message": (
                "All validations passed" if all_valid
                else f"Validation issues found: {len(discrepancies)} discrepancy(ies)"
            )
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "validation_failed",
            "message": f"Registry validation failed: {str(e)}"
        }


def get_registry_stats(registry_path: Optional[str] = None) -> dict[str, Any]:
    """
    Get statistics about the registry.

    Args:
        registry_path: Optional path to registry file

    Returns:
        Dictionary with registry statistics
    """
    try:
        result = load_registry(registry_path)
        if result["status"] != "success":
            return result

        registry = result["data"]
        parcels = registry.get("parcels", [])

        if not parcels:
            return {
                "status": "success",
                "data": {
                    "total_parcels": 0,
                    "message": "Registry is empty"
                },
                "message": "Registry statistics retrieved"
            }

        # Calculate statistics
        total_area = sum(p.get("area_sqm", 0) for p in parcels)
        unique_owners = len(set(p.get("owner", "") for p in parcels))

        return {
            "status": "success",
            "data": {
                "total_parcels": len(parcels),
                "unique_owners": unique_owners,
                "total_area_sqm": round(total_area, 2),
                "total_area_hectares": round(total_area * 0.0001, 4),
                "metadata": registry.get("metadata", {})
            },
            "message": f"Registry contains {len(parcels)} parcels"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "stats_failed",
            "message": f"Failed to get registry stats: {str(e)}"
        }
