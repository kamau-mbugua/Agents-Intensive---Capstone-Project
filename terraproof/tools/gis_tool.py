"""
TerraProof GIS Tool Module

Geometry validation and spatial analysis functions using Shapely and PyProj.

Tools:
    - validate_polygon: Check polygon topology validity
    - calculate_polygon_area: Compute area with CRS support
    - check_polygon_overlap: Detect overlaps between polygons
    - compare_geometries: Compare sketch vs ground truth geometry

All tools follow the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message
"""

import json
from pathlib import Path
from typing import Any, Union

# GIS imports with graceful fallback
try:
    from shapely.geometry import Polygon, MultiPolygon, shape, mapping
    from shapely.validation import explain_validity, make_valid
    from shapely.ops import unary_union
    import shapely.wkt
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

try:
    from pyproj import CRS, Transformer
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False


# Type alias for coordinates
CoordinateList = list[tuple[float, float]]


def _parse_coordinates(
    coordinates: Union[CoordinateList, str, dict]
) -> tuple[Union[Polygon, None], str]:
    """
    Parse coordinates from various input formats.

    Supports:
        - List of tuples: [(x1, y1), (x2, y2), ...]
        - GeoJSON dict: {"type": "Polygon", "coordinates": [...]}
        - WKT string: "POLYGON((x1 y1, x2 y2, ...))"

    Returns:
        Tuple of (Polygon or None, error_message or "")
    """
    if not SHAPELY_AVAILABLE:
        return None, "Shapely not installed"

    try:
        # Handle list of tuples
        if isinstance(coordinates, list):
            if len(coordinates) < 3:
                return None, "Polygon requires at least 3 points"
            return Polygon(coordinates), ""

        # Handle GeoJSON dict
        if isinstance(coordinates, dict):
            geom = shape(coordinates)
            if isinstance(geom, (Polygon, MultiPolygon)):
                return geom if isinstance(geom, Polygon) else geom.geoms[0], ""
            return None, f"Expected Polygon, got {geom.geom_type}"

        # Handle WKT string
        if isinstance(coordinates, str):
            geom = shapely.wkt.loads(coordinates)
            if isinstance(geom, (Polygon, MultiPolygon)):
                return geom if isinstance(geom, Polygon) else geom.geoms[0], ""
            return None, f"Expected Polygon, got {geom.geom_type}"

        return None, f"Unsupported coordinate format: {type(coordinates)}"

    except Exception as e:
        return None, f"Failed to parse coordinates: {str(e)}"


def validate_polygon(
    coordinates: str
) -> dict[str, Any]:
    """
    Validate polygon topology and geometry.

    Checks for:
    - Valid polygon (closed, sufficient points)
    - No self-intersections
    - Correct ring orientation
    - No duplicate points

    Args:
        coordinates: Polygon as GeoJSON string, WKT string, or file path to GeoJSON

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"is_valid": bool, "issues": list, "geometry_type": str}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    # Handle file path input
    if isinstance(coordinates, str) and (coordinates.endswith('.geojson') or coordinates.endswith('.json')):
        try:
            path = Path(coordinates)
            if path.exists():
                with open(path, 'r') as f:
                    geojson_data = json.load(f)
                    # Extract geometry from GeoJSON Feature or raw geometry
                    if geojson_data.get('type') == 'Feature':
                        coordinates = geojson_data.get('geometry', {})
                    else:
                        coordinates = geojson_data
        except Exception as e:
            return {
                "status": "error",
                "error_type": "file_read_error",
                "message": f"Failed to read GeoJSON file: {str(e)}"
            }

    # Parse JSON string to dict if needed
    if isinstance(coordinates, str) and coordinates.strip().startswith('{'):
        try:
            coordinates = json.loads(coordinates)
        except json.JSONDecodeError:
            pass  # Not JSON, might be WKT
    if not SHAPELY_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "Shapely not installed. Run: pip install shapely"
        }

    polygon, error = _parse_coordinates(coordinates)
    if error:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": error
        }

    try:
        issues = []
        is_valid = polygon.is_valid

        # Check validity
        if not is_valid:
            validity_reason = explain_validity(polygon)
            issues.append(f"Invalid geometry: {validity_reason}")

        # Check if empty
        if polygon.is_empty:
            issues.append("Polygon is empty")
            is_valid = False

        # Check ring orientation (exterior should be counter-clockwise)
        if hasattr(polygon.exterior, 'is_ccw'):
            if not polygon.exterior.is_ccw:
                issues.append("Exterior ring has incorrect orientation (should be counter-clockwise)")

        # Check for duplicate consecutive points
        coords = list(polygon.exterior.coords)
        for i in range(len(coords) - 1):
            if coords[i] == coords[i + 1]:
                issues.append(f"Duplicate consecutive point at index {i}")

        # Check minimum points
        if len(coords) < 4:  # 3 points + closing point
            issues.append(f"Insufficient points: {len(coords)} (minimum 4 required)")
            is_valid = False

        # Check for self-intersection
        if not polygon.is_simple:
            issues.append("Polygon has self-intersections")
            is_valid = False

        # Attempt to fix if invalid
        fixed_polygon = None
        if not is_valid:
            try:
                fixed_polygon = make_valid(polygon)
                if fixed_polygon.is_valid:
                    issues.append("Geometry can be auto-corrected")
            except Exception:
                pass

        return {
            "status": "success",
            "data": {
                "is_valid": is_valid,
                "issues": issues,
                "geometry_type": polygon.geom_type,
                "num_points": len(coords),
                "num_interior_rings": len(polygon.interiors),
                "can_auto_fix": fixed_polygon is not None and fixed_polygon.is_valid,
                "bounds": polygon.bounds,  # (minx, miny, maxx, maxy)
            },
            "message": "Valid polygon" if is_valid else f"Invalid polygon: {len(issues)} issue(s) found"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "validation_failed",
            "message": f"Polygon validation failed: {str(e)}"
        }


def calculate_polygon_area(
    coordinates: str,
    source_crs: str = "EPSG:4326",
    target_crs: str = "EPSG:32636"  # UTM zone 36N (good for East Africa)
) -> dict[str, Any]:
    """
    Calculate polygon area with coordinate reference system support.

    For accurate area calculation, coordinates are projected from
    geographic (lat/lon) to a projected CRS (meters).

    Args:
        coordinates: Polygon as GeoJSON string, WKT string, or file path to GeoJSON
        source_crs: Source coordinate reference system (default: WGS84)
        target_crs: Target CRS for area calculation (default: UTM 36N)

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"area_sqm": float, "area_acres": float, "area_hectares": float}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    # Handle file path input
    if isinstance(coordinates, str) and (coordinates.endswith('.geojson') or coordinates.endswith('.json')):
        try:
            path = Path(coordinates)
            if path.exists():
                with open(path, 'r') as f:
                    geojson_data = json.load(f)
                    if geojson_data.get('type') == 'Feature':
                        coordinates = geojson_data.get('geometry', {})
                    else:
                        coordinates = geojson_data
        except Exception as e:
            return {
                "status": "error",
                "error_type": "file_read_error",
                "message": f"Failed to read GeoJSON file: {str(e)}"
            }

    # Parse JSON string to dict if needed
    if isinstance(coordinates, str) and coordinates.strip().startswith('{'):
        try:
            coordinates = json.loads(coordinates)
        except json.JSONDecodeError:
            pass

    if not SHAPELY_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "Shapely not installed. Run: pip install shapely"
        }

    polygon, error = _parse_coordinates(coordinates)
    if error:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": error
        }

    try:
        # If PyProj is available, transform to projected CRS for accurate area
        if PYPROJ_AVAILABLE:
            try:
                transformer = Transformer.from_crs(
                    CRS(source_crs),
                    CRS(target_crs),
                    always_xy=True
                )

                # Transform polygon coordinates
                exterior_coords = list(polygon.exterior.coords)
                projected_coords = [
                    transformer.transform(x, y)
                    for x, y in exterior_coords
                ]
                projected_polygon = Polygon(projected_coords)

                area_sqm = projected_polygon.area
                perimeter_m = projected_polygon.length

            except Exception as proj_error:
                # Fallback to unprojected area (less accurate for geographic coords)
                area_sqm = polygon.area
                perimeter_m = polygon.length
                # Note: This will be in square degrees if source is geographic

        else:
            # Without PyProj, use raw polygon area
            area_sqm = polygon.area
            perimeter_m = polygon.length

        # Convert to other units
        area_acres = area_sqm * 0.000247105
        area_hectares = area_sqm * 0.0001
        area_sqft = area_sqm * 10.7639

        return {
            "status": "success",
            "data": {
                "area_sqm": round(area_sqm, 2),
                "area_sqft": round(area_sqft, 2),
                "area_acres": round(area_acres, 4),
                "area_hectares": round(area_hectares, 4),
                "perimeter_m": round(perimeter_m, 2),
                "source_crs": source_crs,
                "calculation_crs": target_crs if PYPROJ_AVAILABLE else source_crs,
                "pyproj_used": PYPROJ_AVAILABLE
            },
            "message": f"Area calculated: {area_sqm:,.2f} sq meters ({area_acres:.4f} acres)"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "calculation_failed",
            "message": f"Area calculation failed: {str(e)}"
        }


def _parse_input_to_coordinates(input_str: str):
    """Helper to parse string input to coordinates for _parse_coordinates."""
    if isinstance(input_str, str) and (input_str.endswith('.geojson') or input_str.endswith('.json')):
        try:
            path = Path(input_str)
            if path.exists():
                with open(path, 'r') as f:
                    geojson_data = json.load(f)
                    if geojson_data.get('type') == 'Feature':
                        return geojson_data.get('geometry', {})
                    return geojson_data
        except Exception:
            pass
    if isinstance(input_str, str) and input_str.strip().startswith('{'):
        try:
            return json.loads(input_str)
        except json.JSONDecodeError:
            pass
    return input_str


def check_polygon_overlap(
    polygon1: str,
    polygon2: str
) -> dict[str, Any]:
    """
    Check for overlap between two polygons.

    Detects:
    - Full containment (one inside another)
    - Partial overlap
    - Adjacent (touching boundaries)
    - No intersection

    Args:
        polygon1: First polygon as GeoJSON string, WKT, or file path
        polygon2: Second polygon as GeoJSON string, WKT, or file path

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"overlaps": bool, "overlap_area": float, "overlap_percent": float,
                     "relationship": str}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    # Parse inputs
    polygon1 = _parse_input_to_coordinates(polygon1)
    polygon2 = _parse_input_to_coordinates(polygon2)

    if not SHAPELY_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "Shapely not installed. Run: pip install shapely"
        }

    poly1, error1 = _parse_coordinates(polygon1)
    if error1:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": f"Polygon 1: {error1}"
        }

    poly2, error2 = _parse_coordinates(polygon2)
    if error2:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": f"Polygon 2: {error2}"
        }

    try:
        # Determine spatial relationship
        overlaps = poly1.intersects(poly2)
        touches = poly1.touches(poly2)
        contains = poly1.contains(poly2)
        within = poly1.within(poly2)

        # Calculate overlap if exists
        if overlaps and not touches:
            intersection = poly1.intersection(poly2)
            overlap_area = intersection.area
            overlap_percent_of_p1 = (overlap_area / poly1.area) * 100 if poly1.area > 0 else 0
            overlap_percent_of_p2 = (overlap_area / poly2.area) * 100 if poly2.area > 0 else 0
        else:
            overlap_area = 0.0
            overlap_percent_of_p1 = 0.0
            overlap_percent_of_p2 = 0.0

        # Determine relationship type
        if contains:
            relationship = "contains"
            description = "Polygon 1 fully contains Polygon 2"
        elif within:
            relationship = "within"
            description = "Polygon 1 is fully within Polygon 2"
        elif touches:
            relationship = "adjacent"
            description = "Polygons share a boundary but do not overlap"
        elif overlaps:
            relationship = "overlaps"
            description = f"Polygons overlap by {overlap_percent_of_p1:.1f}% of P1 area"
        else:
            relationship = "disjoint"
            description = "Polygons do not intersect"

        return {
            "status": "success",
            "data": {
                "overlaps": overlaps and not touches,
                "touches": touches,
                "contains": contains,
                "within": within,
                "relationship": relationship,
                "overlap_area": round(overlap_area, 4),
                "overlap_percent_of_polygon1": round(overlap_percent_of_p1, 2),
                "overlap_percent_of_polygon2": round(overlap_percent_of_p2, 2),
                "polygon1_area": round(poly1.area, 4),
                "polygon2_area": round(poly2.area, 4),
            },
            "message": description
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "overlap_check_failed",
            "message": f"Overlap check failed: {str(e)}"
        }


def compare_geometries(
    sketch: str,
    ground_truth: str,
    tolerance: float = 0.001
) -> dict[str, Any]:
    """
    Compare a sketch geometry against ground truth reference.

    Calculates:
    - Geometry similarity score (IoU - Intersection over Union)
    - Area difference
    - Boundary deviation
    - Shape similarity

    Args:
        sketch: Sketch polygon as GeoJSON string, WKT, or file path
        ground_truth: Reference polygon as GeoJSON string, WKT, or file path
        tolerance: Distance tolerance for boundary comparison (in coordinate units)

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"match_score": float, "area_difference": float,
                     "iou_score": float, "boundary_issues": list}
            - error_type: Error category on failure
            - message: Human-readable description
    """
    # Parse inputs
    sketch = _parse_input_to_coordinates(sketch)
    ground_truth = _parse_input_to_coordinates(ground_truth)

    if not SHAPELY_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "Shapely not installed. Run: pip install shapely"
        }

    sketch_poly, error1 = _parse_coordinates(sketch)
    if error1:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": f"Sketch polygon: {error1}"
        }

    truth_poly, error2 = _parse_coordinates(ground_truth)
    if error2:
        return {
            "status": "error",
            "error_type": "invalid_input",
            "message": f"Ground truth polygon: {error2}"
        }

    try:
        # Calculate Intersection over Union (IoU)
        intersection = sketch_poly.intersection(truth_poly)
        union = sketch_poly.union(truth_poly)

        intersection_area = intersection.area
        union_area = union.area

        iou_score = intersection_area / union_area if union_area > 0 else 0.0

        # Calculate area difference
        sketch_area = sketch_poly.area
        truth_area = truth_poly.area
        area_difference = abs(sketch_area - truth_area)
        area_difference_percent = (area_difference / truth_area) * 100 if truth_area > 0 else 0

        # Calculate Hausdorff distance (maximum boundary deviation)
        hausdorff_distance = sketch_poly.hausdorff_distance(truth_poly)

        # Calculate symmetric difference (non-overlapping areas)
        symmetric_diff = sketch_poly.symmetric_difference(truth_poly)
        symmetric_diff_area = symmetric_diff.area

        # Identify boundary issues
        boundary_issues = []

        if area_difference_percent > 10:
            boundary_issues.append(f"Significant area mismatch: {area_difference_percent:.1f}% difference")

        if hausdorff_distance > tolerance * 10:
            boundary_issues.append(f"Boundary deviation detected: max distance {hausdorff_distance:.4f}")

        if not sketch_poly.intersects(truth_poly):
            boundary_issues.append("Sketch does not overlap with ground truth at all")

        if iou_score < 0.5:
            boundary_issues.append(f"Low geometry match: IoU score {iou_score:.2f}")

        # Calculate overall match score (weighted combination)
        # 60% IoU + 25% area match + 15% containment bonus
        area_match = 1.0 - min(area_difference_percent / 100, 1.0)
        containment_bonus = 0.15 if sketch_poly.intersects(truth_poly) else 0.0

        match_score = (0.60 * iou_score) + (0.25 * area_match) + containment_bonus
        match_score = min(match_score, 1.0)  # Cap at 1.0

        # Determine verdict
        if match_score >= 0.90:
            verdict = "EXCELLENT"
            description = "Sketch closely matches ground truth"
        elif match_score >= 0.75:
            verdict = "GOOD"
            description = "Sketch mostly matches ground truth with minor deviations"
        elif match_score >= 0.50:
            verdict = "MODERATE"
            description = "Sketch has notable differences from ground truth"
        elif match_score >= 0.25:
            verdict = "POOR"
            description = "Sketch significantly differs from ground truth"
        else:
            verdict = "MISMATCH"
            description = "Sketch does not match ground truth"

        return {
            "status": "success",
            "data": {
                "match_score": round(match_score, 3),
                "iou_score": round(iou_score, 3),
                "verdict": verdict,
                "sketch_area": round(sketch_area, 4),
                "ground_truth_area": round(truth_area, 4),
                "area_difference": round(area_difference, 4),
                "area_difference_percent": round(area_difference_percent, 2),
                "hausdorff_distance": round(hausdorff_distance, 6),
                "symmetric_difference_area": round(symmetric_diff_area, 4),
                "boundary_issues": boundary_issues,
                "tolerance_used": tolerance
            },
            "message": description
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "comparison_failed",
            "message": f"Geometry comparison failed: {str(e)}"
        }


def load_geojson(file_path: str) -> dict[str, Any]:
    """
    Load polygon from a GeoJSON file.

    Args:
        file_path: Path to GeoJSON file

    Returns:
        Dictionary with polygon data or error
    """
    try:
        path = Path(file_path)
        if not path.exists():
            return {
                "status": "error",
                "error_type": "file_not_found",
                "message": f"GeoJSON file not found: {file_path}"
            }

        with open(path, 'r') as f:
            geojson_data = json.load(f)

        # Handle FeatureCollection
        if geojson_data.get("type") == "FeatureCollection":
            features = geojson_data.get("features", [])
            if not features:
                return {
                    "status": "error",
                    "error_type": "empty_file",
                    "message": "GeoJSON FeatureCollection is empty"
                }
            geometry = features[0].get("geometry")
            properties = features[0].get("properties", {})

        # Handle single Feature
        elif geojson_data.get("type") == "Feature":
            geometry = geojson_data.get("geometry")
            properties = geojson_data.get("properties", {})

        # Handle direct geometry
        else:
            geometry = geojson_data
            properties = {}

        if not geometry:
            return {
                "status": "error",
                "error_type": "invalid_geojson",
                "message": "No geometry found in GeoJSON"
            }

        return {
            "status": "success",
            "data": {
                "geometry": geometry,
                "properties": properties,
                "file_path": str(path.absolute())
            },
            "message": f"Successfully loaded GeoJSON from {path.name}"
        }

    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "error_type": "invalid_json",
            "message": f"Invalid JSON format: {str(e)}"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "load_failed",
            "message": f"Failed to load GeoJSON: {str(e)}"
        }
