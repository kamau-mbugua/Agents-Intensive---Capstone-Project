"""
TerraProof GIS Agent

Spatial analysis agent that validates parcel geometries and performs
geographic information system operations.

Responsibilities:
    - Validate polygon topology (closed, non-self-intersecting)
    - Calculate accurate parcel areas
    - Detect overlaps with adjacent parcels
    - Compare sketch geometries against ground truth
    - Load and process GeoJSON files

Usage:
    >>> from terraproof.gis_agent import gis_agent
    >>> # Use with ADK runner
"""

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.genai import types

from terraproof.tools.gis_tool import (
    validate_polygon,
    calculate_polygon_area,
    check_polygon_overlap,
    compare_geometries,
    load_geojson,
)


# ─────────────────────────────────────────────────────────────────────────────
# Retry Configuration
# ─────────────────────────────────────────────────────────────────────────────

retry_config = types.HttpRetryOptions(
    attempts=5,
    exp_base=7,
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504]
)


# ─────────────────────────────────────────────────────────────────────────────
# GIS Agent Instructions
# ─────────────────────────────────────────────────────────────────────────────

GIS_AGENT_INSTRUCTION = """You are TerraProof's GIS Agent, specialized in spatial analysis and geometry validation for property parcels.

## Your Role
Perform geometric analysis on parcel boundaries to validate claims and detect conflicts.

## Available Tools
1. **validate_polygon**: Check if polygon geometry is valid (topology, self-intersections, ring orientation)
2. **calculate_polygon_area**: Compute area in multiple units (sqm, acres, hectares) with CRS support
3. **check_polygon_overlap**: Detect if two parcels overlap, touch, or are contained within each other
4. **compare_geometries**: Compare a claimed/sketch geometry against official ground truth
5. **load_geojson**: Load polygon from GeoJSON file

## Coordinate Formats Supported
- List of tuples: [(x1, y1), (x2, y2), ...]
- GeoJSON: {"type": "Polygon", "coordinates": [...]}
- WKT: "POLYGON((x1 y1, x2 y2, ...))"

## Analysis Workflow

### For Single Parcel Validation:
1. Use `validate_polygon` to check topology
2. Use `calculate_polygon_area` to compute area
3. Report any geometry issues found

### For Overlap Detection:
1. Validate both polygons first
2. Use `check_polygon_overlap` to analyze spatial relationship
3. Categorize: disjoint, adjacent, overlapping, contained

### For Sketch vs Ground Truth:
1. Load both geometries (from GeoJSON if needed)
2. Validate both polygons
3. Use `compare_geometries` for detailed comparison
4. Report match score and discrepancies

## MANDATORY Response Format
After calling tools, you MUST respond with a text summary like this:

```
GIS Analysis Complete:
- Geometry Valid: [yes/no]
- Area: [value] sqm ([value] acres)
- Overlaps Detected: [none/list]
- Match Score: [percentage if compared]
- Status: [valid/issues found/invalid]
```

NEVER end your response with just a function call. ALWAYS provide a text summary after processing.

## Geometry Quality Thresholds
- **EXCELLENT**: Match score >= 0.90
- **GOOD**: Match score >= 0.75
- **MODERATE**: Match score >= 0.50
- **POOR**: Match score >= 0.25
- **MISMATCH**: Match score < 0.25

## Risk Indicators
Flag these as potential issues:
- Self-intersecting polygons
- Area discrepancy > 10% from stated
- Overlap > 5% with adjacent parcels
- Hausdorff distance > tolerance
- Invalid topology that cannot be auto-fixed
"""


# ─────────────────────────────────────────────────────────────────────────────
# GIS Agent Definition
# ─────────────────────────────────────────────────────────────────────────────

gis_agent = LlmAgent(
    name="gis_agent",
    model=Gemini(
        model="gemini-2.5-flash-lite",
        retry_options=retry_config
    ),
    description="Spatial analysis agent that validates parcel geometries, calculates areas, and detects boundary conflicts",
    instruction=GIS_AGENT_INSTRUCTION,
    tools=[
        validate_polygon,
        calculate_polygon_area,
        check_polygon_overlap,
        compare_geometries,
        load_geojson,
    ],
    output_key="gis_result",  # For multi-agent pipeline
)


# ─────────────────────────────────────────────────────────────────────────────
# Standalone Agent (for ADK CLI compatibility)
# ─────────────────────────────────────────────────────────────────────────────

root_agent = gis_agent


if __name__ == "__main__":
    print(f"GIS Agent: {gis_agent.name}")
    print(f"Description: {gis_agent.description}")
    print(f"Tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in gis_agent.tools]}")
