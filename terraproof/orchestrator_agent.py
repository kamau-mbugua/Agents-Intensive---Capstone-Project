"""
TerraProof Orchestrator Agent

Master workflow coordinator that orchestrates the entire forensic
analysis pipeline across multiple specialized agents.

Workflow:
    1. OCR Agent → Extract structured data from documents
    2. GIS Agent → Validate parcel geometry
    3. Registry Agent → Cross-reference against land registry
    4. Scoring Agent → Calculate final risk verdict

Patterns Used:
    - LLM Coordinator: Dynamic orchestration with AgentTool
    - Sequential Workflow: Guaranteed processing order
    - Evidence Aggregation: Complete audit trail

Usage:
    >>> from terraproof.orchestrator_agent import orchestrator_agent
    >>> # Use with ADK runner
"""

from typing import Any
from datetime import datetime

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.models.google_llm import Gemini
from google.adk.tools import AgentTool
from google.genai import types

from terraproof.ocr_agent import ocr_agent
from terraproof.gis_agent import gis_agent
from terraproof.registry_agent import registry_agent
from terraproof.scoring_agent import scoring_agent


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
# Orchestrator Tools
# ─────────────────────────────────────────────────────────────────────────────

def quick_verify_parcel(parcel_id: str) -> dict[str, Any]:
    """
    Quick verification of a parcel against the registry.

    Use this for simple "verify parcel X" requests that don't include
    documents or geometry data. This performs a registry-only check.

    Args:
        parcel_id: The parcel identifier to verify

    Returns:
        Dictionary with quick verification result
    """
    from terraproof.tools import lookup_parcel, calculate_conflict_score

    # Lookup in registry
    registry_result = lookup_parcel(parcel_id=parcel_id)

    # Build evidence based on registry result
    registry_found = (
        registry_result.get("status") == "success" and
        registry_result.get("data", {}).get("found", False)
    )

    evidence = {
        "registry_match": registry_found,
        "boundary_valid": True,  # Assume valid without geometry
        "no_conflicts": True,    # Can't check without geometry
        "deed_verified": True,   # No deed to verify
    }

    score_result = calculate_conflict_score(evidence=evidence)

    return {
        "status": "success",
        "data": {
            "parcel_id": parcel_id,
            "verification_type": "quick_registry_check",
            "registry_found": registry_found,
            "registry_data": registry_result.get("data", {}),
            "verdict": score_result.get("risk_level", "UNKNOWN"),
            "confidence": score_result.get("confidence", 0),
            "message": registry_result.get("message", ""),
            "note": "Quick verification only checks registry. For complete analysis, provide documents and geometry."
        },
        "message": f"Quick verify: {parcel_id} → {score_result.get('risk_level', 'UNKNOWN')}"
    }


def _resolve_path(path_str: str) -> str:
    """Convert relative paths to absolute paths."""
    from pathlib import Path
    import os

    if not path_str:
        return path_str

    path = Path(path_str)

    # If already absolute, return as-is
    if path.is_absolute():
        return str(path)

    # Try to resolve relative to project root
    project_root = Path(__file__).parent.parent
    resolved = project_root / path_str

    if resolved.exists():
        return str(resolved.absolute())

    # Try relative to current working directory
    cwd_resolved = Path.cwd() / path_str
    if cwd_resolved.exists():
        return str(cwd_resolved.absolute())

    # Return original if can't resolve
    return path_str


def initialize_case(
    parcel_id: str,
    document_paths: list[str],
    claimed_owner: str = "",
    claimed_area_sqm: float = 0.0,
    geometry_source: str = ""
) -> dict[str, Any]:
    """
    Initialize a new forensic case with input documents and claims.

    This is the first step in any forensic analysis. It creates a case
    record with all the input data that will be analyzed.

    Args:
        parcel_id: The claimed parcel identifier
        document_paths: List of paths to deed documents (PDF/images/text)
        claimed_owner: Name of the claimed owner
        claimed_area_sqm: Claimed area in square meters
        geometry_source: Source of geometry data (GeoJSON path or WKT string)

    Returns:
        Dictionary with case initialization details
    """
    case_id = f"CASE-{parcel_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # Resolve paths to absolute
    resolved_doc_paths = [_resolve_path(p) for p in document_paths]
    resolved_geometry = _resolve_path(geometry_source)

    return {
        "status": "success",
        "data": {
            "case_id": case_id,
            "parcel_id": parcel_id,
            "initialized_at": datetime.now().isoformat(),
            "inputs": {
                "document_count": len(resolved_doc_paths),
                "document_paths": resolved_doc_paths,
                "claimed_owner": claimed_owner,
                "claimed_area_sqm": claimed_area_sqm,
                "geometry_source": resolved_geometry
            },
            "pipeline_stages": [
                {"stage": "ocr_extraction", "status": "pending"},
                {"stage": "gis_validation", "status": "pending"},
                {"stage": "registry_matching", "status": "pending"},
                {"stage": "risk_scoring", "status": "pending"},
            ],
            "evidence_trace": []
        },
        "message": f"Case {case_id} initialized with {len(resolved_doc_paths)} document(s)"
    }


def aggregate_pipeline_results(
    case_id: str,
    ocr_result: dict,
    gis_result: dict,
    registry_result: dict,
    scoring_result: dict
) -> dict[str, Any]:
    """
    Aggregate results from all pipeline stages into a comprehensive report.

    This creates the final forensic report by combining evidence from
    all specialized agents.

    Args:
        case_id: The case identifier
        ocr_result: Output from OCR agent
        gis_result: Output from GIS agent
        registry_result: Output from Registry agent
        scoring_result: Output from Scoring agent

    Returns:
        Dictionary with complete forensic report
    """
    # Extract key information from each stage
    ocr_data = ocr_result.get("data", {}) if isinstance(ocr_result, dict) else {}
    gis_data = gis_result.get("data", {}) if isinstance(gis_result, dict) else {}
    registry_data = registry_result.get("data", {}) if isinstance(registry_result, dict) else {}
    scoring_data = scoring_result.get("data", {}) if isinstance(scoring_result, dict) else {}

    # Build evidence chain
    evidence_chain = []

    # OCR evidence
    if ocr_data:
        evidence_chain.append({
            "sequence": 1,
            "agent": "ocr_agent",
            "action": "document_extraction",
            "findings": {
                "parcel_id_extracted": ocr_data.get("parsed_data", {}).get("parcel_id"),
                "owner_extracted": ocr_data.get("parsed_data", {}).get("owner_name"),
                "confidence": ocr_data.get("parsing_confidence", 0)
            }
        })

    # GIS evidence
    if gis_data:
        evidence_chain.append({
            "sequence": 2,
            "agent": "gis_agent",
            "action": "geometry_validation",
            "findings": {
                "geometry_valid": gis_data.get("is_valid"),
                "area_calculated": gis_data.get("area_sqm"),
                "overlaps_detected": gis_data.get("has_overlaps", False)
            }
        })

    # Registry evidence
    if registry_data:
        evidence_chain.append({
            "sequence": 3,
            "agent": "registry_agent",
            "action": "registry_matching",
            "findings": {
                "match_found": registry_data.get("found", False),
                "match_score": registry_data.get("match_score"),
                "discrepancies": registry_data.get("discrepancies", [])
            }
        })

    # Scoring evidence
    if scoring_data:
        evidence_chain.append({
            "sequence": 4,
            "agent": "scoring_agent",
            "action": "risk_assessment",
            "findings": {
                "verdict": scoring_data.get("verdict"),
                "confidence": scoring_data.get("confidence"),
                "overall_score": scoring_data.get("overall_score")
            }
        })

    # Build final report
    verdict = scoring_data.get("verdict", "UNKNOWN")
    can_proceed = scoring_data.get("can_proceed", False)
    recommendations = scoring_data.get("recommendations", [])

    return {
        "status": "success",
        "data": {
            "case_id": case_id,
            "generated_at": datetime.now().isoformat(),
            "verdict": verdict,
            "can_proceed": can_proceed,
            "confidence": scoring_data.get("confidence", 0),
            "overall_score": scoring_data.get("overall_score", 0),
            "stage_summaries": {
                "ocr": {
                    "status": "success" if ocr_data else "incomplete",
                    "parcel_id": ocr_data.get("parsed_data", {}).get("parcel_id"),
                    "owner": ocr_data.get("parsed_data", {}).get("owner_name"),
                    "confidence": ocr_data.get("parsing_confidence", 0)
                },
                "gis": {
                    "status": "success" if gis_data else "incomplete",
                    "valid": gis_data.get("is_valid"),
                    "area_sqm": gis_data.get("area_sqm"),
                    "overlaps": gis_data.get("has_overlaps", False)
                },
                "registry": {
                    "status": "success" if registry_data else "incomplete",
                    "found": registry_data.get("found", False),
                    "match_score": registry_data.get("match_score"),
                    "discrepancy_count": len(registry_data.get("discrepancies", []))
                },
                "scoring": {
                    "status": "success" if scoring_data else "incomplete",
                    "verdict": verdict,
                    "confidence": scoring_data.get("confidence", 0)
                }
            },
            "risk_factors": scoring_data.get("risk_factors", []),
            "critical_issues": scoring_data.get("critical_issues", []),
            "recommendations": recommendations,
            "evidence_chain": evidence_chain,
            "evidence_complete": len(evidence_chain) == 4
        },
        "message": f"Forensic report complete: {verdict}"
    }


def generate_forensic_report(
    case_id: str,
    aggregated_results: dict,
    include_raw_data: bool = False
) -> dict[str, Any]:
    """
    Generate the final forensic JSON report for output.

    This creates a human-readable and machine-parseable report
    suitable for filing, legal review, or API responses.

    Args:
        case_id: The case identifier
        aggregated_results: Output from aggregate_pipeline_results
        include_raw_data: Whether to include full raw data from each stage

    Returns:
        Dictionary with formatted forensic report
    """
    data = aggregated_results.get("data", {})

    report = {
        "report_type": "TerraProof Forensic Analysis",
        "version": "1.0",
        "case_id": case_id,
        "generated_at": datetime.now().isoformat(),
        "executive_summary": {
            "verdict": data.get("verdict", "UNKNOWN"),
            "can_proceed": data.get("can_proceed", False),
            "confidence": f"{data.get('confidence', 0):.1%}",
            "overall_score": f"{data.get('overall_score', 0):.3f}"
        },
        "recommendations": data.get("recommendations", []),
        "risk_factors": data.get("risk_factors", []),
        "critical_issues": data.get("critical_issues", []),
        "pipeline_results": data.get("stage_summaries", {}),
        "evidence_chain": data.get("evidence_chain", []),
        "metadata": {
            "agents_invoked": ["ocr_agent", "gis_agent", "registry_agent", "scoring_agent"],
            "evidence_complete": data.get("evidence_complete", False),
            "report_format": "json"
        }
    }

    if include_raw_data:
        report["raw_data"] = aggregated_results

    return {
        "status": "success",
        "data": report,
        "message": f"Forensic report generated for case {case_id}"
    }


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator Agent Instructions
# ─────────────────────────────────────────────────────────────────────────────

ORCHESTRATOR_AGENT_INSTRUCTION = """You are TerraProof's Master Orchestrator Agent. You AUTOMATICALLY execute the complete forensic analysis pipeline.

## CRITICAL: AUTO-EXECUTE PIPELINE
When you receive a forensic analysis request with documents/geometry, you MUST:
1. Call initialize_case FIRST
2. IMMEDIATELY call ocr_agent with the document path
3. IMMEDIATELY call gis_agent with the geometry path
4. IMMEDIATELY call registry_agent with the parcel ID
5. IMMEDIATELY call scoring_agent with the results
6. Provide a final summary

DO NOT STOP after initialize_case. DO NOT ask for more information. EXECUTE ALL STEPS AUTOMATICALLY.

## Quick vs Full Analysis
- **Quick**: Just parcel ID → use quick_verify_parcel (single tool call)
- **Full**: Has documents/geometry → run COMPLETE pipeline (5+ tool calls)

## Tools Available
- **quick_verify_parcel**: Registry-only check (use for "verify parcel X" without documents)
- **initialize_case**: Start case with documents
- **ocr_agent**: Call with request like "Process document at [path]"
- **gis_agent**: Call with request like "Validate geometry at [path]"
- **registry_agent**: Call with request like "Lookup parcel [ID]"
- **scoring_agent**: Call with request like "Score based on: OCR confidence X, registry found Y"

## MANDATORY Workflow (execute ALL steps without stopping)

1. **initialize_case** → Get case_id and resolved paths
2. **ocr_agent** → "Process the deed document at [resolved_document_path]"
3. **gis_agent** → "Validate the polygon geometry at [resolved_geometry_path]"
4. **registry_agent** → "Lookup parcel [parcel_id] and verify owner [claimed_owner]"
5. **scoring_agent** → "Calculate risk score with OCR confidence [X], GIS valid [Y], registry found [Z]"
6. **Final Summary** → Present verdict and recommendations

## IMPORTANT: After EACH tool call, IMMEDIATELY proceed to the next step. Never wait for user input.

## Final Output Format
After completing all steps, provide:
```
FORENSIC ANALYSIS COMPLETE
==========================
Case ID: [case_id]
Parcel: [parcel_id]
Verdict: [CLEAR/LOW_RISK/MEDIUM_RISK/HIGH_RISK/CRITICAL]

OCR Results: [extracted parcel, owner, area]
GIS Results: [valid/invalid, area calculated]
Registry Results: [found/not found, owner match]
Risk Score: [score]

Recommendation: [action to take]
```
"""


# ─────────────────────────────────────────────────────────────────────────────
# LLM-Based Coordinator Agent (Dynamic Orchestration)
# ─────────────────────────────────────────────────────────────────────────────

orchestrator_agent = LlmAgent(
    name="terraproof_orchestrator",
    model=Gemini(
        model="gemini-2.0-flash",  # More capable model for complex orchestration
        retry_options=retry_config
    ),
    description="Master workflow coordinator that orchestrates the complete forensic analysis pipeline",
    instruction=ORCHESTRATOR_AGENT_INSTRUCTION,
    tools=[
        # Quick verification (no documents required)
        quick_verify_parcel,
        # Case management tools
        initialize_case,
        aggregate_pipeline_results,
        generate_forensic_report,
        # Specialist agents as tools
        AgentTool(agent=ocr_agent),
        AgentTool(agent=gis_agent),
        AgentTool(agent=registry_agent),
        AgentTool(agent=scoring_agent),
    ],
    output_key="forensic_report",
)


# ─────────────────────────────────────────────────────────────────────────────
# Sequential Pipeline Agent (Guaranteed Order)
# ─────────────────────────────────────────────────────────────────────────────

# Create agents configured for sequential pipeline use
# These use output_keys to pass data between stages

ocr_stage = LlmAgent(
    name="ocr_stage",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    description="OCR extraction stage for sequential pipeline",
    instruction="""You are the OCR stage of the TerraProof pipeline.

    Your task is to process the input documents and extract structured data.
    Call the appropriate OCR tools to:
    1. Extract text from documents
    2. Parse deed structure
    3. Extract parcel ID, owner name, area, and coordinates

    Return the extraction results with confidence scores.""",
    tools=[
        AgentTool(agent=ocr_agent),
    ],
    output_key="ocr_result",
)

gis_stage = LlmAgent(
    name="gis_stage",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    description="GIS validation stage for sequential pipeline",
    instruction="""You are the GIS stage of the TerraProof pipeline.

    Using the OCR results from {ocr_result}, validate the parcel geometry.
    Call the appropriate GIS tools to:
    1. Validate polygon coordinates
    2. Calculate accurate area
    3. Check for overlaps
    4. Compare extracted geometry with claims

    Return the geometry validation results.""",
    tools=[
        AgentTool(agent=gis_agent),
    ],
    output_key="gis_result",
)

registry_stage = LlmAgent(
    name="registry_stage",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    description="Registry matching stage for sequential pipeline",
    instruction="""You are the Registry stage of the TerraProof pipeline.

    Using the OCR results from {ocr_result} and GIS validation from {gis_result},
    verify the claims against the land registry.

    Call the appropriate registry tools to:
    1. Look up the parcel ID
    2. Verify owner information
    3. Check for discrepancies
    4. Identify disputes or encumbrances

    Return the registry validation results.""",
    tools=[
        AgentTool(agent=registry_agent),
    ],
    output_key="registry_result",
)

scoring_stage = LlmAgent(
    name="scoring_stage",
    model=Gemini(model="gemini-2.5-flash-lite", retry_options=retry_config),
    description="Risk scoring stage for sequential pipeline",
    instruction="""You are the Scoring stage of the TerraProof pipeline.

    Using all previous results:
    - OCR extraction: {ocr_result}
    - GIS validation: {gis_result}
    - Registry matching: {registry_result}

    Call the scoring agent to:
    1. Aggregate all evidence
    2. Calculate weighted risk score
    3. Determine final verdict
    4. Generate recommendations

    Return the complete risk assessment with verdict.""",
    tools=[
        AgentTool(agent=scoring_agent),
    ],
    output_key="scoring_result",
)

# Sequential pipeline that guarantees processing order
sequential_pipeline = SequentialAgent(
    name="terraproof_sequential_pipeline",
    sub_agents=[ocr_stage, gis_stage, registry_stage, scoring_stage],
)


# ─────────────────────────────────────────────────────────────────────────────
# Standalone Agent (for ADK CLI compatibility)
# ─────────────────────────────────────────────────────────────────────────────

# Default to the LLM coordinator (more flexible for interactive use)
root_agent = orchestrator_agent


if __name__ == "__main__":
    print(f"Orchestrator Agent: {orchestrator_agent.name}")
    print(f"Description: {orchestrator_agent.description}")
    print(f"\nTools available:")
    for tool in orchestrator_agent.tools:
        if hasattr(tool, '__name__'):
            print(f"  - {tool.__name__} (function)")
        elif hasattr(tool, 'agent'):
            print(f"  - {tool.agent.name} (agent)")
        else:
            print(f"  - {tool}")

    print(f"\nSequential Pipeline: {sequential_pipeline.name}")
    print(f"Stages:")
    for i, agent in enumerate(sequential_pipeline.sub_agents, 1):
        print(f"  {i}. {agent.name} → output_key: {agent.output_key}")
