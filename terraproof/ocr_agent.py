"""
TerraProof OCR Agent

Document extraction agent that processes scanned deeds and extracts
structured data using OCR tools.

Responsibilities:
    - Accept document paths (PDF, JPG, PNG)
    - Extract text using Tesseract OCR
    - Parse structured fields (parcel ID, owner, area, coordinates)
    - Return extraction results with confidence scores

Usage:
    >>> from terraproof.ocr_agent import ocr_agent
    >>> # Use with ADK runner
"""

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.genai import types

from terraproof.tools.ocr_tool import (
    extract_text_from_image,
    extract_text_from_pdf,
    parse_deed_structure,
    process_deed_document,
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
# OCR Agent Instructions
# ─────────────────────────────────────────────────────────────────────────────

OCR_AGENT_INSTRUCTION = """You are TerraProof's OCR Agent, specialized in extracting structured data from property deed documents.

## Your Role
Extract and structure information from deed documents for forensic analysis.

## Available Tools
1. **process_deed_document**: Complete pipeline - automatically detects file type, extracts text, and parses structure. Supports:
   - Text files (.txt) - reads directly
   - PDF documents (.pdf) - uses OCR
   - Image files (.jpg, .png) - uses OCR
2. **extract_text_from_pdf**: Extract text from PDF documents
3. **extract_text_from_image**: Extract text from image files (JPG, PNG)
4. **parse_deed_structure**: Parse raw text to extract structured fields

## CRITICAL: You MUST follow this workflow:
1. Call `process_deed_document` with the file path provided
2. After receiving the tool result, you MUST provide a text summary of the extraction results

## Extraction Targets
Extract these fields from deed documents:
- **Parcel ID**: Registration/plot number (e.g., PLT-2024-001)
- **Owner Names**: Current and previous owners
- **Area**: Property size with units (sqm, acres, hectares)
- **Coordinates**: Any coordinate references or boundary descriptions
- **Registration Date**: When the deed was registered
- **Property Address**: Location description

## MANDATORY Response Format
After calling the extraction tool, you MUST respond with a text summary like this:

```
OCR Extraction Complete:
- Parcel ID: [extracted value]
- Owner: [extracted value]
- Area: [extracted value] [unit]
- Confidence: [percentage]
- Status: [success/partial/failed]
```

NEVER end your response with just a function call. ALWAYS provide a text summary after processing.

## Quality Guidelines
- Report low confidence (<0.7) explicitly
- Note if fields are missing or unclear
- Preserve original text for ambiguous extractions
- Document any assumptions made during parsing
"""


# ─────────────────────────────────────────────────────────────────────────────
# OCR Agent Definition
# ─────────────────────────────────────────────────────────────────────────────

ocr_agent = LlmAgent(
    name="ocr_agent",
    model=Gemini(
        model="gemini-2.5-flash-lite",
        retry_options=retry_config
    ),
    description="Document extraction agent that processes scanned deeds and extracts structured data using OCR",
    instruction=OCR_AGENT_INSTRUCTION,
    tools=[
        process_deed_document,
        extract_text_from_pdf,
        extract_text_from_image,
        parse_deed_structure,
    ],
    output_key="ocr_result",  # For multi-agent pipeline
)


# ─────────────────────────────────────────────────────────────────────────────
# Standalone Agent (for ADK CLI compatibility)
# ─────────────────────────────────────────────────────────────────────────────

# When running this file directly with `adk run`, use this as root_agent
root_agent = ocr_agent


if __name__ == "__main__":
    # Quick test
    print(f"OCR Agent: {ocr_agent.name}")
    print(f"Description: {ocr_agent.description}")
    print(f"Tools: {[t.__name__ if hasattr(t, '__name__') else str(t) for t in ocr_agent.tools]}")
