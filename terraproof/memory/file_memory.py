"""
TerraProof File-Based Memory Module

File-based memory storage for case data and evidence.

Functions:
    - save_case_memory: Save case memory to file
    - load_case_memory: Load case memory from file
    - save_evidence: Save evidence artifacts
    - search_case_memories: Search across case memories
    - delete_case_memory: Delete a case memory
    - list_case_memories: List all case memories

All functions follow the ADK pattern of returning dictionaries with:
    - status: "success" or "error"
    - data: Result payload (on success)
    - error_type: Error category (on error)
    - message: Human-readable message
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# Default memory directory
DEFAULT_MEMORY_DIR = Path(__file__).parent.parent.parent / "memory"


def save_case_memory(
    case_id: str,
    memory: dict[str, Any],
    memory_dir: Optional[str] = None
) -> dict[str, Any]:
    """
    Save case memory to a JSON file.

    Args:
        case_id: Unique case identifier
        memory: Dictionary containing case memory data
        memory_dir: Optional custom memory directory

    Returns:
        Dictionary with status and file path
    """
    try:
        dir_path = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR
        dir_path.mkdir(parents=True, exist_ok=True)

        file_path = dir_path / f"{case_id}.json"

        # Add metadata
        memory_data = {
            "case_id": case_id,
            "saved_at": datetime.now().isoformat(),
            "memory": memory
        }

        with open(file_path, "w") as f:
            json.dump(memory_data, f, indent=2, default=str)

        return {
            "status": "success",
            "case_id": case_id,
            "file_path": str(file_path),
            "message": f"Case memory saved: {case_id}"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "save_failed",
            "message": f"Failed to save case memory: {str(e)}"
        }


def load_case_memory(
    case_id: str,
    memory_dir: Optional[str] = None
) -> dict[str, Any]:
    """
    Load case memory from a JSON file.

    Args:
        case_id: Unique case identifier
        memory_dir: Optional custom memory directory

    Returns:
        Dictionary with status and memory data
    """
    try:
        dir_path = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR
        file_path = dir_path / f"{case_id}.json"

        if not file_path.exists():
            return {
                "status": "error",
                "error_type": "not_found",
                "message": f"Case memory not found: {case_id}"
            }

        with open(file_path) as f:
            memory_data = json.load(f)

        return {
            "status": "success",
            "case_id": case_id,
            "memory": memory_data.get("memory", memory_data),
            "saved_at": memory_data.get("saved_at"),
            "message": f"Case memory loaded: {case_id}"
        }

    except json.JSONDecodeError as e:
        return {
            "status": "error",
            "error_type": "invalid_json",
            "message": f"Invalid JSON in case memory: {str(e)}"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": "load_failed",
            "message": f"Failed to load case memory: {str(e)}"
        }


def save_evidence(
    case_id: str,
    evidence_type: str,
    evidence: dict[str, Any],
    evidence_dir: Optional[str] = None
) -> dict[str, Any]:
    """
    Save evidence artifact to file.

    Args:
        case_id: Case identifier
        evidence_type: Type of evidence (deed, polygon, scan, etc.)
        evidence: Evidence data dictionary
        evidence_dir: Optional custom evidence directory

    Returns:
        Dictionary with status and file path
    """
    try:
        dir_path = Path(evidence_dir) if evidence_dir else DEFAULT_MEMORY_DIR / "evidence"
        case_dir = dir_path / case_id
        case_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        file_name = f"{evidence_type}_{timestamp}.json"
        file_path = case_dir / file_name

        evidence_data = {
            "case_id": case_id,
            "evidence_type": evidence_type,
            "saved_at": datetime.now().isoformat(),
            "data": evidence
        }

        with open(file_path, "w") as f:
            json.dump(evidence_data, f, indent=2, default=str)

        return {
            "status": "success",
            "case_id": case_id,
            "evidence_type": evidence_type,
            "file_path": str(file_path),
            "message": f"Evidence saved: {evidence_type} for {case_id}"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "save_failed",
            "message": f"Failed to save evidence: {str(e)}"
        }


def search_case_memories(
    query: str = "",
    memory_dir: Optional[str] = None,
    limit: int = 10
) -> dict[str, Any]:
    """
    Search across case memories.

    Args:
        query: Search query (searches in case IDs and memory content)
        memory_dir: Optional custom memory directory
        limit: Maximum number of results

    Returns:
        Dictionary with matching case IDs and metadata
    """
    try:
        dir_path = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR

        if not dir_path.exists():
            return {
                "status": "success",
                "matches": [],
                "total": 0,
                "message": "Memory directory not found"
            }

        matches = []
        query_lower = query.lower()

        for file_path in dir_path.glob("*.json"):
            try:
                with open(file_path) as f:
                    data = json.load(f)

                case_id = data.get("case_id", file_path.stem)
                memory = data.get("memory", {})

                # Search in case ID and memory content
                content_str = json.dumps(memory, default=str).lower()

                if not query or query_lower in case_id.lower() or query_lower in content_str:
                    matches.append({
                        "case_id": case_id,
                        "saved_at": data.get("saved_at"),
                        "file_path": str(file_path)
                    })

                    if len(matches) >= limit:
                        break

            except (json.JSONDecodeError, Exception):
                continue

        return {
            "status": "success",
            "matches": matches,
            "total": len(matches),
            "query": query,
            "message": f"Found {len(matches)} matching case(s)"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "search_failed",
            "message": f"Search failed: {str(e)}"
        }


def delete_case_memory(
    case_id: str,
    memory_dir: Optional[str] = None
) -> dict[str, Any]:
    """
    Delete a case memory file.

    Args:
        case_id: Case identifier
        memory_dir: Optional custom memory directory

    Returns:
        Dictionary with status
    """
    try:
        dir_path = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR
        file_path = dir_path / f"{case_id}.json"

        if not file_path.exists():
            return {
                "status": "error",
                "error_type": "not_found",
                "message": f"Case memory not found: {case_id}"
            }

        file_path.unlink()

        return {
            "status": "success",
            "case_id": case_id,
            "message": f"Case memory deleted: {case_id}"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "delete_failed",
            "message": f"Failed to delete case memory: {str(e)}"
        }


def list_case_memories(
    memory_dir: Optional[str] = None,
    limit: int = 100
) -> dict[str, Any]:
    """
    List all case memories.

    Args:
        memory_dir: Optional custom memory directory
        limit: Maximum number of results

    Returns:
        Dictionary with case list and metadata
    """
    try:
        dir_path = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR

        if not dir_path.exists():
            return {
                "status": "success",
                "cases": [],
                "total": 0,
                "message": "Memory directory not found"
            }

        cases = []
        for file_path in sorted(dir_path.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                with open(file_path) as f:
                    data = json.load(f)

                cases.append({
                    "case_id": data.get("case_id", file_path.stem),
                    "saved_at": data.get("saved_at"),
                    "file_path": str(file_path),
                    "size_bytes": file_path.stat().st_size
                })

                if len(cases) >= limit:
                    break

            except (json.JSONDecodeError, Exception):
                continue

        return {
            "status": "success",
            "cases": cases,
            "total": len(cases),
            "message": f"Found {len(cases)} case memory file(s)"
        }

    except Exception as e:
        return {
            "status": "error",
            "error_type": "list_failed",
            "message": f"Failed to list case memories: {str(e)}"
        }
