"""
TerraProof Memory Module

Session and memory service configuration for the TerraProof system.

Components:
    - Session Services: Short-term conversation memory
        - InMemorySessionService (development)
        - DatabaseSessionService (production)
    - Memory Services: Long-term knowledge storage
        - InMemoryMemoryService
    - Context Compaction: Token optimization for long cases
    - Callbacks: Automated memory persistence

Memory Architecture:
    - Short-term: Session history per case (session_id = case_{parcel_id}_{timestamp})
    - Long-term: Cross-case pattern recognition and historical analysis

Example:
    >>> from terraproof.memory import get_session_service, get_memory_service
    >>> session_service = get_session_service(persistent=False)
    >>> memory_service = get_memory_service()
    >>>
    >>> # Or use the complete runner factory
    >>> from terraproof.memory import create_terraproof_runner
    >>> runner = create_terraproof_runner(agent=my_agent)
"""

from terraproof.memory.memory_config import (
    # Session ID generation
    generate_case_session_id,
    generate_user_id,
    # Service factories
    get_session_service,
    get_memory_service,
    reset_memory_service,
    # Compaction
    get_compaction_config,
    # Callbacks
    auto_save_memory_callback,
    create_case_completion_callback,
    # Runner factory
    create_terraproof_runner,
    # Utilities
    list_active_sessions,
    get_session_history,
    search_case_history,
    get_memory_config_summary,
    # Constants
    DEFAULT_MAX_CONTEXT_TOKENS,
)

# File-based memory convenience functions
from terraproof.memory.file_memory import (
    save_case_memory,
    load_case_memory,
    save_evidence,
    search_case_memories,
    delete_case_memory,
    list_case_memories,
)

__all__ = [
    # Session ID generation
    "generate_case_session_id",
    "generate_user_id",
    # Service factories
    "get_session_service",
    "get_memory_service",
    "reset_memory_service",
    # Compaction
    "get_compaction_config",
    # Callbacks
    "auto_save_memory_callback",
    "create_case_completion_callback",
    # Runner factory
    "create_terraproof_runner",
    # Utilities
    "list_active_sessions",
    "get_session_history",
    "search_case_history",
    "get_memory_config_summary",
    # Constants
    "DEFAULT_MAX_CONTEXT_TOKENS",
    # File-based memory functions
    "save_case_memory",
    "load_case_memory",
    "save_evidence",
    "search_case_memories",
    "delete_case_memory",
    "list_case_memories",
]
