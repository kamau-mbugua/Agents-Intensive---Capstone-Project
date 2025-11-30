"""
TerraProof Memory Configuration

Session and memory service configuration for the TerraProof forensic system.

Components:
    - Session Services: Short-term conversation memory
        - InMemorySessionService (development)
        - DatabaseSessionService (production)
    - Memory Services: Long-term knowledge storage
    - Context Management: Token optimization for long cases
    - Callbacks: Automated memory persistence

Memory Architecture:
    - Short-term: Session history per case (session_id = case_{parcel_id}_{timestamp})
    - Long-term: Cross-case pattern recognition and historical analysis

Usage:
    >>> from terraproof.memory import get_session_service, get_memory_service
    >>> session_service = get_session_service(persistent=False)
    >>> memory_service = get_memory_service()
"""

import os
from datetime import datetime
from typing import Any, Optional, Callable
from pathlib import Path

from google.adk.sessions import InMemorySessionService, DatabaseSessionService
from google.adk.memory import InMemoryMemoryService
from google.adk.runners import Runner


# ─────────────────────────────────────────────────────────────────────────────
# Configuration Constants
# ─────────────────────────────────────────────────────────────────────────────

# Default paths
DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "terraproof_sessions.db"

# Environment variable names
ENV_SESSION_TYPE = "TERRAPROOF_SESSION_TYPE"
ENV_DB_PATH = "TERRAPROOF_DB_PATH"
ENV_MAX_TOKENS = "MAX_CONTEXT_TOKENS"

# Default values
DEFAULT_SESSION_TYPE = "memory"  # "memory" or "database"
DEFAULT_MAX_CONTEXT_TOKENS = 8000


# ─────────────────────────────────────────────────────────────────────────────
# Session ID Generation
# ─────────────────────────────────────────────────────────────────────────────

def generate_case_session_id(
    parcel_id: str,
    prefix: str = "case"
) -> str:
    """
    Generate a unique session ID for a forensic case.

    Format: {prefix}_{parcel_id}_{timestamp}
    Example: case_PLT-2024-001_20250115103045

    Args:
        parcel_id: The parcel ID being analyzed
        prefix: Session ID prefix (default: "case")

    Returns:
        Unique session ID string
    """
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    # Sanitize parcel_id for use in session ID
    safe_parcel_id = parcel_id.replace("/", "-").replace(" ", "_")
    return f"{prefix}_{safe_parcel_id}_{timestamp}"


def generate_user_id(analyst_name: Optional[str] = None) -> str:
    """
    Generate a user ID for session tracking.

    Args:
        analyst_name: Optional analyst name

    Returns:
        User ID string
    """
    if analyst_name:
        return f"analyst_{analyst_name.lower().replace(' ', '_')}"
    return f"analyst_anonymous_{datetime.now().strftime('%Y%m%d')}"


# ─────────────────────────────────────────────────────────────────────────────
# Session Service Factory
# ─────────────────────────────────────────────────────────────────────────────

def get_session_service(
    persistent: Optional[bool] = None,
    db_path: Optional[str] = None
) -> InMemorySessionService | DatabaseSessionService:
    """
    Get the appropriate session service based on configuration.

    Args:
        persistent: If True, use DatabaseSessionService. If False, use InMemory.
                   If None, check environment variable TERRAPROOF_SESSION_TYPE.
        db_path: Path to database file (only for persistent sessions).
                If None, check TERRAPROOF_DB_PATH or use default.

    Returns:
        Session service instance

    Example:
        >>> # Development (in-memory)
        >>> session_service = get_session_service(persistent=False)
        >>>
        >>> # Production (persistent)
        >>> session_service = get_session_service(persistent=True)
    """
    # Determine persistence mode
    if persistent is None:
        session_type = os.getenv(ENV_SESSION_TYPE, DEFAULT_SESSION_TYPE)
        persistent = session_type.lower() == "database"

    if persistent:
        # Use persistent database sessions
        if db_path is None:
            db_path = os.getenv(ENV_DB_PATH, str(DEFAULT_DB_PATH))

        return DatabaseSessionService(
            database_path=db_path,
            app_name="TerraProof"
        )
    else:
        # Use in-memory sessions (development)
        return InMemorySessionService()


# ─────────────────────────────────────────────────────────────────────────────
# Memory Service Factory
# ─────────────────────────────────────────────────────────────────────────────

# Global memory service instance (singleton pattern)
_memory_service: Optional[InMemoryMemoryService] = None


def get_memory_service() -> InMemoryMemoryService:
    """
    Get the long-term memory service (singleton).

    The memory service stores completed case analyses for:
    - Cross-case pattern recognition
    - Historical conflict detection
    - Owner history tracking
    - Area discrepancy patterns

    Returns:
        Memory service instance

    Example:
        >>> memory_service = get_memory_service()
        >>> # Store a session in memory
        >>> await memory_service.add_session_to_memory(session)
    """
    global _memory_service

    if _memory_service is None:
        _memory_service = InMemoryMemoryService()

    return _memory_service


def reset_memory_service() -> None:
    """Reset the memory service (useful for testing)."""
    global _memory_service
    _memory_service = None


# ─────────────────────────────────────────────────────────────────────────────
# Context Management Configuration
# ─────────────────────────────────────────────────────────────────────────────

class ContextConfig:
    """
    Configuration for context/token management in long-running cases.

    This provides a simple configuration object for managing context size.
    Actual compaction implementation depends on ADK version.
    """

    def __init__(self, max_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS):
        self.max_tokens = max_tokens

    def __repr__(self) -> str:
        return f"ContextConfig(max_tokens={self.max_tokens})"


def get_compaction_config(
    max_tokens: Optional[int] = None
) -> ContextConfig:
    """
    Get context management configuration for long-running cases.

    Args:
        max_tokens: Maximum tokens before context optimization.
                   If None, check MAX_CONTEXT_TOKENS env var or use default.

    Returns:
        Context configuration object

    Example:
        >>> config = get_compaction_config(max_tokens=8000)
        >>> print(f"Max tokens: {config.max_tokens}")
    """
    if max_tokens is None:
        max_tokens = int(os.getenv(ENV_MAX_TOKENS, str(DEFAULT_MAX_CONTEXT_TOKENS)))

    return ContextConfig(max_tokens=max_tokens)


# ─────────────────────────────────────────────────────────────────────────────
# Memory Callbacks
# ─────────────────────────────────────────────────────────────────────────────

async def auto_save_memory_callback(callback_context: Any) -> None:
    """
    Callback to automatically save session to long-term memory after each turn.

    Use this callback with agents that should persist their analysis results.

    Example:
        >>> agent = LlmAgent(
        ...     name="my_agent",
        ...     after_agent_callback=auto_save_memory_callback,
        ...     ...
        ... )
    """
    try:
        memory_service = callback_context._invocation_context.memory_service
        session = callback_context._invocation_context.session

        if memory_service and session:
            await memory_service.add_session_to_memory(session)
    except Exception as e:
        # Log but don't fail the agent
        print(f"Warning: Failed to save to memory: {e}")


def create_case_completion_callback(
    on_complete: Optional[Callable[[str, dict], None]] = None
) -> Callable:
    """
    Create a callback for when a forensic case analysis is complete.

    Args:
        on_complete: Optional function to call with (case_id, results)

    Returns:
        Callback function

    Example:
        >>> def handle_completion(case_id, results):
        ...     print(f"Case {case_id} complete: {results['verdict']}")
        >>>
        >>> callback = create_case_completion_callback(handle_completion)
    """
    async def case_completion_callback(callback_context: Any) -> None:
        try:
            # Save to memory
            await auto_save_memory_callback(callback_context)

            # Extract case info if available
            session = callback_context._invocation_context.session
            case_id = session.session_id if session else "unknown"

            # Call user-provided handler
            if on_complete:
                # Try to extract results from session
                results = {
                    "session_id": case_id,
                    "completed_at": datetime.now().isoformat()
                }
                on_complete(case_id, results)

        except Exception as e:
            print(f"Warning: Case completion callback failed: {e}")

    return case_completion_callback


# ─────────────────────────────────────────────────────────────────────────────
# Runner Factory
# ─────────────────────────────────────────────────────────────────────────────

def create_terraproof_runner(
    agent: Any,
    persistent: bool = False,
    enable_memory: bool = True,
    db_path: Optional[str] = None
) -> Runner:
    """
    Create a fully configured Runner for TerraProof agents.

    This is the recommended way to create a Runner with all TerraProof
    features enabled (sessions, memory).

    Args:
        agent: The ADK agent to run
        persistent: Use database sessions (True) or in-memory (False)
        enable_memory: Enable long-term memory service
        db_path: Custom database path for persistent sessions

    Returns:
        Configured Runner instance

    Example:
        >>> from terraproof import scoring_agent
        >>> from terraproof.memory import create_terraproof_runner
        >>>
        >>> runner = create_terraproof_runner(
        ...     agent=scoring_agent,
        ...     persistent=False,
        ...     enable_memory=True
        ... )
        >>>
        >>> response = await runner.run(
        ...     "Analyze parcel PLT-2024-001",
        ...     session_id="case_PLT-2024-001_20250115",
        ...     user_id="analyst_john"
        ... )
    """
    # Get services
    session_service = get_session_service(persistent=persistent, db_path=db_path)
    memory_service = get_memory_service() if enable_memory else None

    # Build runner kwargs
    runner_kwargs = {
        "agent": agent,
        "app_name": "TerraProof",
        "session_service": session_service,
    }

    if memory_service:
        runner_kwargs["memory_service"] = memory_service

    return Runner(**runner_kwargs)


# ─────────────────────────────────────────────────────────────────────────────
# Session Management Utilities
# ─────────────────────────────────────────────────────────────────────────────

async def list_active_sessions(
    session_service: InMemorySessionService | DatabaseSessionService,
    app_name: str = "TerraProof"
) -> list[dict]:
    """
    List all active sessions for the application.

    Args:
        session_service: The session service to query
        app_name: Application name to filter by

    Returns:
        List of session info dictionaries
    """
    try:
        # Note: Implementation depends on session service type
        # InMemorySessionService may not have list functionality
        if hasattr(session_service, 'list_sessions'):
            sessions = await session_service.list_sessions(app_name=app_name)
            return [
                {
                    "session_id": s.session_id,
                    "user_id": s.user_id,
                    "created_at": getattr(s, 'created_at', None)
                }
                for s in sessions
            ]
        return []
    except Exception as e:
        print(f"Warning: Could not list sessions: {e}")
        return []


async def get_session_history(
    session_service: InMemorySessionService | DatabaseSessionService,
    session_id: str,
    user_id: str,
    app_name: str = "TerraProof"
) -> Optional[Any]:
    """
    Retrieve a specific session with its history.

    Args:
        session_service: The session service
        session_id: Session ID to retrieve
        user_id: User ID for the session
        app_name: Application name

    Returns:
        Session object or None if not found
    """
    try:
        session = await session_service.get_session(
            app_name=app_name,
            session_id=session_id,
            user_id=user_id
        )
        return session
    except Exception as e:
        print(f"Warning: Could not retrieve session {session_id}: {e}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Memory Query Utilities
# ─────────────────────────────────────────────────────────────────────────────

async def search_case_history(
    query: str,
    memory_service: Optional[InMemoryMemoryService] = None
) -> list[dict]:
    """
    Search long-term memory for relevant case history.

    Useful for finding similar past cases or patterns.

    Args:
        query: Search query (e.g., parcel ID, owner name, issue type)
        memory_service: Memory service (uses global if None)

    Returns:
        List of matching memory entries
    """
    if memory_service is None:
        memory_service = get_memory_service()

    try:
        # Search memory (implementation depends on memory service capabilities)
        if hasattr(memory_service, 'search'):
            results = await memory_service.search(query)
            return results
        return []
    except Exception as e:
        print(f"Warning: Memory search failed: {e}")
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Configuration Summary
# ─────────────────────────────────────────────────────────────────────────────

def get_memory_config_summary() -> dict:
    """
    Get a summary of current memory configuration.

    Returns:
        Dictionary with configuration details
    """
    return {
        "session_type": os.getenv(ENV_SESSION_TYPE, DEFAULT_SESSION_TYPE),
        "db_path": os.getenv(ENV_DB_PATH, str(DEFAULT_DB_PATH)),
        "max_context_tokens": int(os.getenv(ENV_MAX_TOKENS, str(DEFAULT_MAX_CONTEXT_TOKENS))),
        "memory_service_initialized": _memory_service is not None,
        "defaults": {
            "session_type": DEFAULT_SESSION_TYPE,
            "max_tokens": DEFAULT_MAX_CONTEXT_TOKENS
        }
    }
