"""
TerraProof Scoring Tool Module

Risk assessment and evidence aggregation functions.

Tools:
    - calculate_conflict_score: Calculate overall risk score based on evidence
    - generate_evidence_summary: Generate forensic evidence summary report

All tools follow the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message
"""

from datetime import datetime
from typing import Any


# Risk level definitions
RISK_LEVELS = {
    "CLEAR": {"min_score": 0.85, "description": "No significant issues detected"},
    "LOW_RISK": {"min_score": 0.70, "description": "Minor issues requiring attention"},
    "MEDIUM_RISK": {"min_score": 0.55, "description": "Moderate concerns detected"},
    "HIGH_RISK": {"min_score": 0.40, "description": "Significant issues detected"},
    "CRITICAL": {"min_score": 0.0, "description": "Critical issues requiring immediate action"},
}

# Evidence factor weights
EVIDENCE_WEIGHTS = {
    "registry_match": 0.25,
    "boundary_valid": 0.20,
    "no_conflicts": 0.20,
    "deed_verified": 0.20,
    "owner_match": 0.15,
}


def calculate_conflict_score(evidence: dict[str, Any]) -> dict[str, Any]:
    """
    Calculate overall risk score based on evidence.

    Evaluates multiple evidence factors and produces a weighted confidence
    score and risk level classification.

    Args:
        evidence: Dictionary with evidence factors:
            - registry_match (bool): Parcel found in registry
            - boundary_valid (bool): Polygon geometry is valid
            - no_conflicts (bool): No boundary conflicts detected
            - has_conflicts (bool): Alternative to no_conflicts
            - deed_verified (bool): Deed content verified
            - owner_match (bool): Owner names match

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - risk_level: CLEAR, LOW_RISK, MEDIUM_RISK, HIGH_RISK, or CRITICAL
            - confidence: 0.0-1.0 confidence score
            - factors: Individual factor scores
            - message: Human-readable assessment

    Example:
        >>> result = calculate_conflict_score({
        ...     "registry_match": True,
        ...     "boundary_valid": True,
        ...     "no_conflicts": True,
        ...     "deed_verified": True
        ... })
        >>> print(result["risk_level"])  # "CLEAR"
    """
    if not evidence:
        return {
            "status": "success",
            "risk_level": "MEDIUM_RISK",
            "confidence": 0.5,
            "factors": {},
            "message": "Insufficient evidence for assessment"
        }

    try:
        # Normalize evidence (handle both positive and negative flags)
        normalized = {
            "registry_match": evidence.get("registry_match", True),
            "boundary_valid": evidence.get("boundary_valid", True),
            "no_conflicts": not evidence.get("has_conflicts", not evidence.get("no_conflicts", True)),
            "deed_verified": evidence.get("deed_verified", True),
            "owner_match": evidence.get("owner_match", True),
        }

        # Calculate weighted score
        total_weight = 0.0
        weighted_score = 0.0
        factor_scores = {}

        for factor, is_positive in normalized.items():
            weight = EVIDENCE_WEIGHTS.get(factor, 0.1)
            score = 1.0 if is_positive else 0.0
            factor_scores[factor] = {
                "value": is_positive,
                "score": score,
                "weight": weight,
                "contribution": score * weight
            }
            weighted_score += score * weight
            total_weight += weight

        # Normalize to 0-1 range
        if total_weight > 0:
            confidence = weighted_score / total_weight
        else:
            confidence = 0.5

        # Determine risk level
        risk_level = "CRITICAL"
        for level, config in RISK_LEVELS.items():
            if confidence >= config["min_score"]:
                risk_level = level
                break

        # Generate assessment message
        issues = [f for f, data in factor_scores.items() if not data["value"]]
        if not issues:
            message = f"All evidence factors positive. {RISK_LEVELS[risk_level]['description']}."
        else:
            message = f"Issues detected: {', '.join(issues)}. {RISK_LEVELS[risk_level]['description']}."

        return {
            "status": "success",
            "risk_level": risk_level,
            "confidence": round(confidence, 4),
            "factors": factor_scores,
            "issues": issues,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "scoring_failed",
            "message": f"Score calculation failed: {str(e)}"
        }


def generate_evidence_summary(case_data: dict[str, Any]) -> dict[str, Any]:
    """
    Generate forensic evidence summary report.

    Creates a comprehensive summary of all evidence collected for a case,
    suitable for reporting and audit purposes.

    Args:
        case_data: Dictionary containing case evidence:
            - case_id: Case identifier
            - parcel_id: Parcel identifier
            - registry_data: Registry lookup results
            - ocr_data: OCR extraction results
            - gis_data: GIS validation results
            - conflict_data: Conflict check results
            - score_data: Risk assessment results

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - summary: Text summary of evidence
            - sections: Structured summary sections
            - timestamp: Report generation time

    Example:
        >>> result = generate_evidence_summary({
        ...     "case_id": "CASE-001",
        ...     "parcel_id": "PLT-2024-001",
        ...     "verdict": "CLEAR"
        ... })
    """
    if not case_data:
        return {
            "status": "error",
            "error_type": "no_data",
            "message": "No case data provided for summary"
        }

    try:
        case_id = case_data.get("case_id", "UNKNOWN")
        parcel_id = case_data.get("parcel_id", "UNKNOWN")

        # Build summary sections
        sections = []

        # Case Overview
        sections.append({
            "title": "Case Overview",
            "content": f"Case ID: {case_id}\nParcel ID: {parcel_id}\nGenerated: {datetime.now().isoformat()}"
        })

        # Registry Section
        registry = case_data.get("registry", case_data.get("registry_data", {}))
        if registry:
            status = registry.get("status", "unknown")
            sections.append({
                "title": "Registry Verification",
                "status": status,
                "content": f"Registry lookup: {status}"
            })

        # OCR Section
        ocr = case_data.get("ocr", case_data.get("ocr_data", {}))
        if ocr:
            status = ocr.get("status", "unknown")
            sections.append({
                "title": "Document Analysis",
                "status": status,
                "content": f"OCR extraction: {status}"
            })

        # GIS Section
        gis = case_data.get("gis", case_data.get("gis_data", {}))
        if gis:
            status = gis.get("status", "unknown")
            valid = gis.get("is_valid", gis.get("data", {}).get("is_valid", "unknown"))
            sections.append({
                "title": "Geographic Validation",
                "status": status,
                "valid": valid,
                "content": f"Polygon validation: {status}, Valid: {valid}"
            })

        # Conflict Section
        conflicts = case_data.get("conflicts", case_data.get("conflict_data", {}))
        if conflicts:
            has_conflicts = conflicts.get("has_conflicts", False)
            count = conflicts.get("conflict_count", 0)
            sections.append({
                "title": "Boundary Conflicts",
                "has_conflicts": has_conflicts,
                "count": count,
                "content": f"Conflicts detected: {has_conflicts}, Count: {count}"
            })

        # Score Section
        score = case_data.get("score", case_data.get("score_data", {}))
        if score:
            risk_level = score.get("risk_level", case_data.get("verdict", "UNKNOWN"))
            confidence = score.get("confidence", case_data.get("confidence", 0))
            sections.append({
                "title": "Risk Assessment",
                "risk_level": risk_level,
                "confidence": confidence,
                "content": f"Risk Level: {risk_level}, Confidence: {confidence:.0%}"
            })

        # Generate text summary
        summary_lines = [
            "=" * 60,
            f"TERRAPROOF FORENSIC EVIDENCE SUMMARY",
            "=" * 60,
            f"Case: {case_id}",
            f"Parcel: {parcel_id}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "-" * 60,
        ]

        for section in sections:
            summary_lines.append(f"\n{section['title'].upper()}")
            summary_lines.append("-" * 40)
            summary_lines.append(section.get("content", "No data available"))

        summary_lines.append("\n" + "=" * 60)

        # Get final verdict
        final_verdict = score.get("risk_level", case_data.get("verdict", "UNKNOWN")) if score else case_data.get("verdict", "UNKNOWN")
        final_confidence = score.get("confidence", case_data.get("confidence", 0)) if score else case_data.get("confidence", 0)

        summary_lines.append(f"FINAL VERDICT: {final_verdict}")
        summary_lines.append(f"CONFIDENCE: {final_confidence:.0%}" if isinstance(final_confidence, float) else f"CONFIDENCE: {final_confidence}")
        summary_lines.append("=" * 60)

        return {
            "status": "success",
            "case_id": case_id,
            "parcel_id": parcel_id,
            "summary": "\n".join(summary_lines),
            "sections": sections,
            "verdict": final_verdict,
            "confidence": final_confidence,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "summary_failed",
            "message": f"Summary generation failed: {str(e)}"
        }
