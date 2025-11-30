"""
TerraProof OCR Tool Module

Document parsing and text extraction functions using Tesseract OCR.

Tools:
    - extract_text_from_image: OCR on image files (JPG, PNG)
    - extract_text_from_pdf: OCR on PDF documents
    - parse_deed_structure: Extract structured fields from raw text

All tools follow the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message
"""

import os
import re
from pathlib import Path
from typing import Any

# OCR imports with graceful fallback
try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False


def extract_text_from_image(image_path: str) -> dict[str, Any]:
    """
    Extract text from an image file using Tesseract OCR.

    Args:
        image_path: Absolute or relative path to the image file (JPG, PNG, TIFF)

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"text": str, "confidence": float} on success
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not TESSERACT_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "pytesseract or Pillow not installed. Run: pip install pytesseract Pillow"
        }

    try:
        # Validate file exists
        path = Path(image_path)
        if not path.exists():
            return {
                "status": "error",
                "error_type": "file_not_found",
                "message": f"Image file not found: {image_path}"
            }

        # Validate file extension
        valid_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.gif'}
        if path.suffix.lower() not in valid_extensions:
            return {
                "status": "error",
                "error_type": "invalid_format",
                "message": f"Unsupported image format: {path.suffix}. Supported: {valid_extensions}"
            }

        # Open image and perform OCR
        image = Image.open(image_path)

        # Get OCR data with confidence scores
        ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)

        # Extract text
        text = pytesseract.image_to_string(image)

        # Calculate average confidence (excluding -1 values which indicate no text)
        confidences = [conf for conf in ocr_data['conf'] if conf != -1]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        # Normalize confidence to 0-1 range
        normalized_confidence = avg_confidence / 100.0

        return {
            "status": "success",
            "data": {
                "text": text.strip(),
                "confidence": round(normalized_confidence, 3),
                "word_count": len(text.split()),
                "char_count": len(text)
            },
            "message": f"Successfully extracted {len(text.split())} words from image"
        }

    except pytesseract.TesseractNotFoundError:
        return {
            "status": "error",
            "error_type": "tesseract_not_installed",
            "message": "Tesseract OCR is not installed. Install with: sudo apt-get install tesseract-ocr"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "ocr_failed",
            "message": f"OCR extraction failed: {str(e)}"
        }


def extract_text_from_pdf(pdf_path: str, dpi: int = 300) -> dict[str, Any]:
    """
    Extract text from a PDF document using OCR.

    Converts each PDF page to an image and performs OCR.

    Args:
        pdf_path: Absolute or relative path to the PDF file
        dpi: Resolution for PDF to image conversion (default: 300)

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: {"pages": [{"page_num": int, "text": str, "confidence": float}],
                     "full_text": str, "avg_confidence": float} on success
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not TESSERACT_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "pytesseract or Pillow not installed. Run: pip install pytesseract Pillow"
        }

    if not PDF2IMAGE_AVAILABLE:
        return {
            "status": "error",
            "error_type": "dependency_missing",
            "message": "pdf2image not installed. Run: pip install pdf2image"
        }

    try:
        # Validate file exists
        path = Path(pdf_path)
        if not path.exists():
            return {
                "status": "error",
                "error_type": "file_not_found",
                "message": f"PDF file not found: {pdf_path}"
            }

        if path.suffix.lower() != '.pdf':
            return {
                "status": "error",
                "error_type": "invalid_format",
                "message": f"Expected PDF file, got: {path.suffix}"
            }

        # Convert PDF pages to images
        images = convert_from_path(pdf_path, dpi=dpi)

        pages_data = []
        all_confidences = []
        full_text_parts = []

        for page_num, image in enumerate(images, start=1):
            # Get OCR data with confidence
            ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            text = pytesseract.image_to_string(image)

            # Calculate page confidence
            confidences = [conf for conf in ocr_data['conf'] if conf != -1]
            page_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            normalized_confidence = page_confidence / 100.0

            all_confidences.append(normalized_confidence)
            full_text_parts.append(text.strip())

            pages_data.append({
                "page_num": page_num,
                "text": text.strip(),
                "confidence": round(normalized_confidence, 3),
                "word_count": len(text.split())
            })

        # Calculate overall confidence
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        full_text = "\n\n--- PAGE BREAK ---\n\n".join(full_text_parts)

        return {
            "status": "success",
            "data": {
                "pages": pages_data,
                "full_text": full_text,
                "total_pages": len(pages_data),
                "avg_confidence": round(avg_confidence, 3),
                "total_words": sum(p["word_count"] for p in pages_data)
            },
            "message": f"Successfully extracted text from {len(pages_data)} pages"
        }

    except pytesseract.TesseractNotFoundError:
        return {
            "status": "error",
            "error_type": "tesseract_not_installed",
            "message": "Tesseract OCR is not installed. Install with: sudo apt-get install tesseract-ocr"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "pdf_extraction_failed",
            "message": f"PDF text extraction failed: {str(e)}"
        }


def parse_deed_structure(raw_text: str) -> dict[str, Any]:
    """
    Extract structured fields from raw deed text.

    Parses common deed document patterns to extract:
    - Parcel ID / Registration number
    - Owner names
    - Area measurements
    - Coordinate references
    - Dates

    Args:
        raw_text: Raw OCR text from a deed document

    Returns:
        Dictionary with:
            - status: "success" or "error"
            - data: Structured deed fields
            - error_type: Error category on failure
            - message: Human-readable description
    """
    if not raw_text or not raw_text.strip():
        return {
            "status": "error",
            "error_type": "empty_input",
            "message": "No text provided for parsing"
        }

    try:
        extracted = {
            "parcel_id": None,
            "owner_names": [],
            "area_stated": None,
            "area_unit": None,
            "coordinates_raw": None,
            "registration_date": None,
            "extraction_notes": []
        }

        text = raw_text.upper()
        text_original = raw_text  # Keep original case for names

        # ─────────────────────────────────────────────────────────────────────
        # Extract Parcel ID / Registration Number
        # ─────────────────────────────────────────────────────────────────────
        parcel_patterns = [
            r'PARCEL\s*(?:ID|IDENTIFICATION|NO|NUMBER|#)?[:\s]*(PLT[\-]?\d{4}[\-]?\d+)',  # PLT-2025-001 format
            r'REGISTRATION\s*(?:NO|NUMBER|#)?[:\s]*(PLT[\-]?\d{4}[\-]?\d+)',
            r'PARCEL\s*(?:ID|IDENTIFICATION|NO|NUMBER|#)?[:\s]*([A-Z0-9\-\/]+)',
            r'PLOT\s*(?:NO|NUMBER|#)?[:\s]*([A-Z0-9\-\/]+)',
            r'LOT\s*(?:NO|NUMBER|#)?[:\s]*([A-Z0-9\-\/]+)',
            r'REGISTRATION\s*(?:NO|NUMBER|#)?[:\s]*([A-Z0-9\-\/]+)',
            r'TITLE\s*(?:NO|NUMBER|#)?[:\s]*([A-Z0-9\-\/]+)',
            r'REF(?:ERENCE)?[:\s]*([A-Z]{2,3}[\-\/]?\d{4,}[\-\/]?\d*)',
            r'(PLT[\-]\d{4}[\-]\d+)',  # Standalone PLT format
        ]

        for pattern in parcel_patterns:
            match = re.search(pattern, text)
            if match:
                extracted["parcel_id"] = match.group(1).strip()
                extracted["extraction_notes"].append(f"Parcel ID found via pattern: {pattern[:30]}...")
                break

        # ─────────────────────────────────────────────────────────────────────
        # Extract Owner Names
        # ─────────────────────────────────────────────────────────────────────
        owner_patterns = [
            r'OWNER[:\s]+([A-Z][A-Za-z\s\.\,]+?)(?:\n|,\s*(?:OF|RESIDING))',
            r'REGISTERED\s+(?:TO|IN\s+THE\s+NAME\s+OF)[:\s]+([A-Z][A-Za-z\s\.\,]+?)(?:\n|,)',
            r'GRANTEE[:\s]+([A-Z][A-Za-z\s\.\,]+?)(?:\n|,)',
            r'PURCHASER[:\s]+([A-Z][A-Za-z\s\.\,]+?)(?:\n|,)',
            r'(?:MR\.|MRS\.|MS\.|DR\.)\s+([A-Z][A-Za-z\s]+)',
        ]

        for pattern in owner_patterns:
            matches = re.findall(pattern, text_original, re.IGNORECASE)
            for match in matches:
                name = match.strip()
                # Clean up the name
                name = re.sub(r'\s+', ' ', name)
                if len(name) > 3 and name not in extracted["owner_names"]:
                    extracted["owner_names"].append(name)

        if extracted["owner_names"]:
            extracted["extraction_notes"].append(f"Found {len(extracted['owner_names'])} owner name(s)")

        # ─────────────────────────────────────────────────────────────────────
        # Extract Area Measurements
        # ─────────────────────────────────────────────────────────────────────
        area_patterns = [
            (r'(\d+[\.,]?\d*)\s*(?:SQUARE\s*METERS?|SQ\.?\s*M\.?|M2|M²)', 'sqm'),
            (r'(\d+[\.,]?\d*)\s*(?:ACRES?)', 'acres'),
            (r'(\d+[\.,]?\d*)\s*(?:HECTARES?|HA)', 'hectares'),
            (r'(\d+[\.,]?\d*)\s*(?:SQUARE\s*FEET|SQ\.?\s*FT\.?|FT2|FT²)', 'sqft'),
            (r'AREA[:\s]+(\d+[\.,]?\d*)', 'unknown'),
            (r'MEASURING[:\s]+(\d+[\.,]?\d*)', 'unknown'),
        ]

        for pattern, unit in area_patterns:
            match = re.search(pattern, text)
            if match:
                area_str = match.group(1).replace(',', '.')
                try:
                    extracted["area_stated"] = float(area_str)
                    extracted["area_unit"] = unit
                    extracted["extraction_notes"].append(f"Area found: {extracted['area_stated']} {unit}")
                    break
                except ValueError:
                    continue

        # ─────────────────────────────────────────────────────────────────────
        # Extract Coordinate References
        # ─────────────────────────────────────────────────────────────────────
        coord_patterns = [
            r'COORDINATES?[:\s]+([^\n]+)',
            r'LAT(?:ITUDE)?[:\s]*([\-]?\d+\.?\d*)[,\s]+LON(?:GITUDE)?[:\s]*([\-]?\d+\.?\d*)',
            r'([\-]?\d{1,3}\.\d{4,})[,\s]+([\-]?\d{1,3}\.\d{4,})',
            r'UTM[:\s]+([^\n]+)',
            r'BOUNDARY\s+POINTS?[:\s]+([^\n]+)',
        ]

        for pattern in coord_patterns:
            match = re.search(pattern, text)
            if match:
                if len(match.groups()) == 2:
                    extracted["coordinates_raw"] = f"{match.group(1)}, {match.group(2)}"
                else:
                    extracted["coordinates_raw"] = match.group(1).strip()
                extracted["extraction_notes"].append("Coordinate reference found")
                break

        # ─────────────────────────────────────────────────────────────────────
        # Extract Dates
        # ─────────────────────────────────────────────────────────────────────
        date_patterns = [
            r'(?:DATED?|REGISTERED|ISSUED)[:\s]+(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            r'(\d{1,2}(?:ST|ND|RD|TH)?\s+(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s+\d{4})',
            r'(\d{4}[\/\-]\d{2}[\/\-]\d{2})',
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted["registration_date"] = match.group(1).strip()
                extracted["extraction_notes"].append("Registration date found")
                break

        # Calculate extraction confidence based on fields found
        fields_found = sum([
            extracted["parcel_id"] is not None,
            len(extracted["owner_names"]) > 0,
            extracted["area_stated"] is not None,
            extracted["coordinates_raw"] is not None,
            extracted["registration_date"] is not None,
        ])
        extraction_confidence = fields_found / 5.0

        return {
            "status": "success",
            "data": {
                **extracted,
                "extraction_confidence": round(extraction_confidence, 2),
                "fields_extracted": fields_found,
                "total_fields": 5
            },
            "message": f"Extracted {fields_found}/5 deed fields with {extraction_confidence:.0%} confidence"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "parsing_failed",
            "message": f"Deed parsing failed: {str(e)}"
        }


# ─────────────────────────────────────────────────────────────────────────────
# Convenience function for complete deed processing
# ─────────────────────────────────────────────────────────────────────────────

def process_deed_document(file_path: str) -> dict[str, Any]:
    """
    Complete deed processing pipeline: OCR + Parsing.

    Automatically detects file type (PDF or image) and processes accordingly.

    Args:
        file_path: Path to deed document (PDF, JPG, PNG)

    Returns:
        Dictionary with complete extraction results
    """
    path = Path(file_path)

    if not path.exists():
        return {
            "status": "error",
            "error_type": "file_not_found",
            "message": f"File not found: {file_path}"
        }

    # Determine file type and extract text
    suffix = path.suffix.lower()

    if suffix == '.txt':
        # Plain text file - read directly (no OCR needed)
        try:
            with open(path, 'r', encoding='utf-8') as f:
                raw_text = f.read()
            ocr_confidence = 1.0  # Perfect confidence for text files
            ocr_result = {"status": "success"}
        except Exception as e:
            return {
                "status": "error",
                "error_type": "read_failed",
                "message": f"Failed to read text file: {str(e)}"
            }
    elif suffix == '.pdf':
        ocr_result = extract_text_from_pdf(file_path)
        raw_text = ocr_result.get("data", {}).get("full_text", "") if ocr_result["status"] == "success" else ""
        ocr_confidence = ocr_result.get("data", {}).get("avg_confidence", 0.0)
    else:
        ocr_result = extract_text_from_image(file_path)
        raw_text = ocr_result.get("data", {}).get("text", "") if ocr_result["status"] == "success" else ""
        ocr_confidence = ocr_result.get("data", {}).get("confidence", 0.0)

    if ocr_result["status"] == "error":
        return ocr_result

    # Parse the extracted text
    parse_result = parse_deed_structure(raw_text)

    if parse_result["status"] == "error":
        return parse_result

    # Combine results
    return {
        "status": "success",
        "data": {
            "file_path": str(path.absolute()),
            "file_type": path.suffix.lower(),
            "ocr_confidence": ocr_confidence,
            "parsed_data": parse_result["data"],
            "raw_text_preview": raw_text[:500] + "..." if len(raw_text) > 500 else raw_text
        },
        "message": f"Successfully processed deed document: {path.name}"
    }
