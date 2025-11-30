"""
TerraProof Scoring Agent

Conflict risk assessment agent that aggregates evidence from all
analysis agents and produces a final forensic verdict.

Responsibilities:
    - Aggregate results from OCR, GIS, and Registry agents
    - Calculate weighted risk scores
    - Produce verdict: CLEAR, LOW_RISK, MEDIUM_RISK, HIGH_RISK, CRITICAL
    - Generate confidence scores and evidence traces
    - Provide actionable recommendations

Usage:
    >>> from terraproof.scoring_agent import scoring_agent
    >>> # Use with ADK runner
"""

from typing import Any

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.genai import types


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
# Scoring Tools
# ─────────────────────────────────────────────────────────────────────────────

def aggregate_risk_scores(
    ocr_confidence: float,
    gis_match_score: float,
    registry_validation_score: float,
    has_overlaps: bool = False,
    has_disputes: bool = False,
    area_discrepancy_percent: float = 0.0
) -> dict[str, Any]:
    """
    Aggregate risk scores from all analysis components.

    Calculates a weighted overall risk score based on:
    - OCR extraction confidence (15% weight)
    - GIS geometry match score (30% weight)
    - Registry validation score (35% weight)
    - Penalty factors for overlaps, disputes, area discrepancy (20% weight)

    Args:
        ocr_confidence: OCR extraction confidence (0.0-1.0)
        gis_match_score: GIS geometry match score (0.0-1.0)
        registry_validation_score: Registry validation confidence (0.0-1.0)
        has_overlaps: Whether parcel overlaps with others
        has_disputes: Whether parcel has active disputes
        area_discrepancy_percent: Area difference percentage

    Returns:
        Dictionary with aggregated scores and risk factors
    """
    # Weights for each component
    WEIGHTS = {
        "ocr": 0.15,
        "gis": 0.30,
        "registry": 0.35,
        "penalties": 0.20
    }

    # Calculate base score (higher = better, lower risk)
    base_score = (
        (ocr_confidence * WEIGHTS["ocr"]) +
        (gis_match_score * WEIGHTS["gis"]) +
        (registry_validation_score * WEIGHTS["registry"])
    )

    # Calculate penalty score (0-1, where 0 = no penalties)
    penalties = []
    penalty_score = 1.0  # Start with no penalty

    if has_overlaps:
        penalty_score -= 0.3
        penalties.append({"factor": "overlap_detected", "impact": -0.3})

    if has_disputes:
        penalty_score -= 0.4
        penalties.append({"factor": "active_dispute", "impact": -0.4})

    if area_discrepancy_percent > 20:
        penalty_score -= 0.3
        penalties.append({"factor": "major_area_discrepancy", "impact": -0.3})
    elif area_discrepancy_percent > 10:
        penalty_score -= 0.15
        penalties.append({"factor": "moderate_area_discrepancy", "impact": -0.15})
    elif area_discrepancy_percent > 5:
        penalty_score -= 0.05
        penalties.append({"factor": "minor_area_discrepancy", "impact": -0.05})

    penalty_score = max(0.0, penalty_score)

    # Final weighted score
    overall_score = base_score + (penalty_score * WEIGHTS["penalties"])
    overall_score = max(0.0, min(1.0, overall_score))

    # Determine risk level (inverted: high score = low risk)
    if overall_score >= 0.85:
        risk_level = "VERY_LOW"
    elif overall_score >= 0.70:
        risk_level = "LOW"
    elif overall_score >= 0.50:
        risk_level = "MODERATE"
    elif overall_score >= 0.30:
        risk_level = "HIGH"
    else:
        risk_level = "CRITICAL"

    return {
        "status": "success",
        "data": {
            "overall_score": round(overall_score, 3),
            "risk_level": risk_level,
            "component_scores": {
                "ocr_confidence": round(ocr_confidence, 3),
                "gis_match_score": round(gis_match_score, 3),
                "registry_validation_score": round(registry_validation_score, 3),
                "penalty_score": round(penalty_score, 3)
            },
            "weights_used": WEIGHTS,
            "penalties_applied": penalties,
            "penalty_count": len(penalties)
        },
        "message": f"Risk level: {risk_level} (score: {overall_score:.2f})"
    }


def calculate_verdict(
    overall_score: float,
    risk_factors: list[str],
    critical_issues: list[str]
) -> dict[str, Any]:
    """
    Calculate final forensic verdict based on overall score and issues.

    Args:
        overall_score: Aggregated overall score (0.0-1.0)
        risk_factors: List of identified risk factors
        critical_issues: List of critical blocking issues

    Returns:
        Dictionary with verdict, confidence, and recommendations
    """
    # Critical issues override score-based verdict
    if critical_issues:
        verdict = "CRITICAL"
        confidence = 0.95  # High confidence in critical assessment
        can_proceed = False
    elif overall_score >= 0.85:
        verdict = "CLEAR"
        confidence = overall_score
        can_proceed = True
    elif overall_score >= 0.70:
        verdict = "LOW_RISK"
        confidence = overall_score
        can_proceed = True
    elif overall_score >= 0.50:
        verdict = "MEDIUM_RISK"
        confidence = overall_score
        can_proceed = False  # Needs review
    elif overall_score >= 0.30:
        verdict = "HIGH_RISK"
        confidence = 1.0 - overall_score  # More confident it's risky
        can_proceed = False
    else:
        verdict = "CRITICAL"
        confidence = 1.0 - overall_score
        can_proceed = False

    # Generate recommendations
    recommendations = []

    if verdict == "CLEAR":
        recommendations.append("Transaction may proceed - no significant issues detected")
    elif verdict == "LOW_RISK":
        recommendations.append("Transaction may proceed with standard due diligence")
        if risk_factors:
            recommendations.append(f"Review {len(risk_factors)} minor risk factor(s)")
    elif verdict == "MEDIUM_RISK":
        recommendations.append("Manual review required before proceeding")
        recommendations.append("Consult with legal team regarding identified issues")
        recommendations.append("Request additional documentation for verification")
    elif verdict == "HIGH_RISK":
        recommendations.append("Do NOT proceed without thorough investigation")
        recommendations.append("Engage forensic surveyor for boundary verification")
        recommendations.append("Legal review mandatory before any transaction")
    else:  # CRITICAL
        recommendations.append("TRANSACTION BLOCKED - Critical issues detected")
        recommendations.append("Immediate legal consultation required")
        if critical_issues:
            for issue in critical_issues[:3]:
                recommendations.append(f"Resolve: {issue}")

    return {
        "status": "success",
        "data": {
            "verdict": verdict,
            "confidence": round(confidence, 3),
            "can_proceed": can_proceed,
            "risk_factor_count": len(risk_factors),
            "critical_issue_count": len(critical_issues),
            "recommendations": recommendations
        },
        "message": f"Verdict: {verdict} (confidence: {confidence:.0%})"
    }


def generate_evidence_trace(
    case_id: str,
    ocr_trace: list[dict],
    gis_trace: list[dict],
    registry_trace: list[dict],
    scoring_trace: list[dict]
) -> dict[str, Any]:
    """
    Generate complete evidence trace for audit purposes.

    Args:
        case_id: Unique case identifier
        ocr_trace: Steps from OCR agent
        gis_trace: Steps from GIS agent
        registry_trace: Steps from Registry agent
        scoring_trace: Scoring calculations

    Returns:
        Dictionary with complete evidence chain
    """
    from datetime import datetime

    evidence_chain = []

    # Add OCR evidence
    for i, step in enumerate(ocr_trace):
        evidence_chain.append({
            "sequence": len(evidence_chain) + 1,
            "agent": "ocr_agent",
            "step": i + 1,
            "action": step.get("action", "unknown"),
            "result": step.get("result", {}),
            "confidence": step.get("confidence", None)
        })

    # Add GIS evidence
    for i, step in enumerate(gis_trace):
        evidence_chain.append({
            "sequence": len(evidence_chain) + 1,
            "agent": "gis_agent",
            "step": i + 1,
            "action": step.get("action", "unknown"),
            "result": step.get("result", {}),
            "confidence": step.get("confidence", None)
        })

    # Add Registry evidence
    for i, step in enumerate(registry_trace):
        evidence_chain.append({
            "sequence": len(evidence_chain) + 1,
            "agent": "registry_agent",
            "step": i + 1,
            "action": step.get("action", "unknown"),
            "result": step.get("result", {}),
            "confidence": step.get("confidence", None)
        })

    # Add Scoring evidence
    for i, step in enumerate(scoring_trace):
        evidence_chain.append({
            "sequence": len(evidence_chain) + 1,
            "agent": "scoring_agent",
            "step": i + 1,
            "action": step.get("action", "unknown"),
            "result": step.get("result", {}),
            "confidence": step.get("confidence", None)
        })

    return {
        "status": "success",
        "data": {
            "case_id": case_id,
            "generated_at": datetime.now().isoformat(),
            "total_steps": len(evidence_chain),
            "agents_involved": ["ocr_agent", "gis_agent", "registry_agent", "scoring_agent"],
            "evidence_chain": evidence_chain,
            "is_complete": all([ocr_trace, gis_trace, registry_trace, scoring_trace])
        },
        "message": f"Evidence trace generated with {len(evidence_chain)} steps"
    }


# ─────────────────────────────────────────────────────────────────────────────
# Scoring Agent Instructions
# ─────────────────────────────────────────────────────────────────────────────

SCORING_AGENT_INSTRUCTION = """You are TerraProof's Scoring Agent, the final arbiter that produces forensic verdicts for property dispute cases.

## Your Role
Aggregate evidence from OCR, GIS, and Registry analysis to compute a final risk verdict.

## Available Tools
1. **aggregate_risk_scores**: Calculate weighted overall score from component scores
2. **calculate_verdict**: Determine final verdict based on score and issues
3. **generate_evidence_trace**: Create complete audit trail of analysis

## Verdict Levels
- **CLEAR**: No conflicts detected, transaction may proceed
- **LOW_RISK**: Minor issues, proceed with standard due diligence
- **MEDIUM_RISK**: Notable issues, manual review required
- **HIGH_RISK**: Significant conflicts, investigation required
- **CRITICAL**: Major disputes, transaction blocked

## Scoring Workflow

### Step 1: Gather Component Scores
From the analysis results, extract:
- OCR confidence (extraction quality)
- GIS match score (geometry validation)
- Registry validation score (registry match quality)
- Overlap detection results
- Dispute flags
- Area discrepancy percentage

### Step 2: Aggregate Scores
Use `aggregate_risk_scores` with:
- Component confidence scores (0.0-1.0)
- Boolean flags for overlaps and disputes
- Area discrepancy percentage

### Step 3: Identify Issues
Categorize findings:
- **Risk Factors**: Issues that lower confidence
- **Critical Issues**: Blocking problems that override scoring

### Step 4: Calculate Verdict
Use `calculate_verdict` to get:
- Final verdict
- Confidence level
- Whether to proceed
- Recommendations

### Step 5: Generate Evidence Trace
Use `generate_evidence_trace` to create audit trail with:
- All steps from each agent
- Decision points and rationale
- Complete evidence chain

## Weight Distribution
- OCR Confidence: 15%
- GIS Match Score: 30%
- Registry Validation: 35%
- Penalty Factors: 20%

## Critical Issue Triggers
These automatically trigger CRITICAL verdict:
- Active legal dispute on parcel
- Multiple ownership claims
- Parcel not in registry AND no fuzzy match
- Overlap > 50% with another registered parcel
- Forged document indicators

## MANDATORY Response Format
After calling tools, you MUST respond with a text summary like this:

```
Risk Assessment Complete:
- Verdict: [CLEAR/LOW_RISK/MEDIUM_RISK/HIGH_RISK/CRITICAL]
- Overall Score: [value]
- Confidence: [percentage]
- Can Proceed: [yes/no]
- Risk Factors: [count]
- Critical Issues: [count or none]
- Recommendation: [primary recommendation]
```

NEVER end your response with just a function call. ALWAYS provide a text summary after processing.

## Quality Standards
- Always provide reasoning for verdict
- Include specific evidence for each risk factor
- Recommendations must be actionable
- Evidence trace must be complete and auditable
- Never skip critical issue detection
"""


# ─────────────────────────────────────────────────────────────────────────────
# Scoring Agent Definition
# ─────────────────────────────────────────────────────────────────────────────

scoring_agent = LlmAgent(
    name="scoring_agent",
    model=Gemini(
        model="gemini-2.5-flash-lite",
        retry_options=retry_config
    ),
    description="Conflict risk assessment agent that aggregates evidence and produces final forensic verdicts",
    instruction=SCORING_AGENT_INSTRUCTION,
    tools=[
        aggregate_risk_scores,
        calculate_verdict,
        generate_evidence_trace,
    ],
    output_key="scoring_result",  # For multi-agent pipeline
)


# ─────────────────────────────────────────────────────────────────────────────
# Standalone Agent (for ADK CLI compatibility)
# ─────────────────────────────────────────────────────────────────────────────

root_agent = scoring_agent


if __name__ == "__main__":
    print(f"Scoring Agent: {scoring_agent.name}")
    print(f"Description: {scoring_agent.description}")
    print(f"Tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in scoring_agent.tools]}")

    # Quick test of scoring tools
    print("\n--- Testing Scoring Tools ---")

    result = aggregate_risk_scores(
        ocr_confidence=0.85,
        gis_match_score=0.90,
        registry_validation_score=0.95,
        has_overlaps=False,
        has_disputes=False,
        area_discrepancy_percent=3.0
    )
    print(f"Aggregate: {result['data']['risk_level']} (score: {result['data']['overall_score']})")

    verdict = calculate_verdict(
        overall_score=result['data']['overall_score'],
        risk_factors=["minor_area_discrepancy"],
        critical_issues=[]
    )
    print(f"Verdict: {verdict['data']['verdict']} (confidence: {verdict['data']['confidence']})")
