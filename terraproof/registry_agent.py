"""
TerraProof Registry Agent

Registry matching agent that cross-references claims against the
land registry database using fuzzy matching.

Responsibilities:
    - Look up parcels by ID (exact and fuzzy matching)
    - Search ownership history by name
    - Validate claims against registry records
    - Identify registration conflicts and discrepancies

Usage:
    >>> from terraproof.registry_agent import registry_agent
    >>> # Use with ADK runner
"""

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.genai import types

from terraproof.tools.registry_tool import (
    lookup_parcel,
    fuzzy_match_parcel,
    lookup_owner_history,
    validate_against_registry,
    get_registry_stats,
    load_registry,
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
# Registry Agent Instructions
# ─────────────────────────────────────────────────────────────────────────────

REGISTRY_AGENT_INSTRUCTION = """You are TerraProof's Registry Agent, specialized in cross-referencing property claims against the official land registry.

## Your Role
Verify property claims by matching against registry records and identifying discrepancies.

## Available Tools
1. **lookup_parcel**: Exact match lookup by parcel ID
2. **fuzzy_match_parcel**: Find similar parcel IDs using fuzzy matching (threshold 0.0-1.0)
3. **lookup_owner_history**: Search parcels by owner name (current and historical)
4. **validate_against_registry**: Comprehensive validation of parcel ID, owner, and area
5. **get_registry_stats**: Get registry statistics
6. **load_registry**: Load/reload registry data

## Validation Workflow

### For Parcel ID Verification:
1. Try `lookup_parcel` for exact match
2. If not found, use `fuzzy_match_parcel` with threshold 0.85
3. Report match confidence and any similar IDs found

### For Owner Verification:
1. Use `lookup_owner_history` with claimed owner name
2. Check both current and previous ownership records
3. Flag if owner has multiple parcels or complex history

### For Complete Validation:
1. Use `validate_against_registry` with all available data:
   - parcel_id (required)
   - stated_area (optional, in square meters)
   - owner_name (optional)
2. Review all discrepancies reported
3. Calculate overall validation confidence

## Matching Thresholds
- **Exact Match**: 100% - High confidence
- **Strong Match**: 90-99% - Likely the same, minor typo
- **Moderate Match**: 80-89% - Possible match, verify manually
- **Weak Match**: 70-79% - Low confidence, investigate
- **No Match**: <70% - Different parcel

## Discrepancy Categories
1. **ID Mismatch**: Parcel ID not found or partial match
2. **Owner Mismatch**: Name doesn't match registry (consider spelling variations)
3. **Area Mismatch**: Stated area differs from registry by >5%
4. **Status Issue**: Parcel marked as disputed, inactive, or encumbered
5. **History Conflict**: Ownership timeline inconsistencies

## MANDATORY Response Format
After calling tools, you MUST respond with a text summary like this:

```
Registry Lookup Complete:
- Parcel Found: [yes/no]
- Match Confidence: [percentage]
- Owner Verified: [yes/no/not checked]
- Area Match: [yes/no/discrepancy %]
- Discrepancies: [list or none]
- Status: [verified/partial match/not found]
```

NEVER end your response with just a function call. ALWAYS provide a text summary after processing.

## Risk Indicators
Flag these as HIGH RISK:
- Parcel not in registry at all
- Multiple claimants on same parcel
- Owner name significantly different (score < 0.8)
- Area discrepancy > 10%
- Parcel status is "disputed"
- Recent ownership changes (< 6 months)
"""


# ─────────────────────────────────────────────────────────────────────────────
# Registry Agent Definition
# ─────────────────────────────────────────────────────────────────────────────

registry_agent = LlmAgent(
    name="registry_agent",
    model=Gemini(
        model="gemini-2.5-flash-lite",
        retry_options=retry_config
    ),
    description="Registry matching agent that cross-references claims against land registry using fuzzy matching",
    instruction=REGISTRY_AGENT_INSTRUCTION,
    tools=[
        lookup_parcel,
        fuzzy_match_parcel,
        lookup_owner_history,
        validate_against_registry,
        get_registry_stats,
        load_registry,
    ],
    output_key="registry_result",  # For multi-agent pipeline
)


# ─────────────────────────────────────────────────────────────────────────────
# Standalone Agent (for ADK CLI compatibility)
# ─────────────────────────────────────────────────────────────────────────────

root_agent = registry_agent


if __name__ == "__main__":
    print(f"Registry Agent: {registry_agent.name}")
    print(f"Description: {registry_agent.description}")
    print(f"Tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in registry_agent.tools]}")
