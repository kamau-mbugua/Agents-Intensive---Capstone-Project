"""
TerraProof: AI-Driven Property Forensic and Conflict-Detection System

Built with Google's Agent Development Kit (ADK), TerraProof orchestrates
multiple specialized agents to process scanned deeds, validate parcel
geometry, cross-reference registry data, and produce comprehensive
forensic reports with evidence traces.

Agents:
    - ocr_agent: Document extraction and parsing
    - gis_agent: Spatial analysis and geometry validation
    - registry_agent: Land registry matching and verification
    - scoring_agent: Conflict risk assessment and verdict generation
    - orchestrator_agent: Master workflow coordinator
    - sequential_pipeline: Guaranteed-order processing pipeline

Example:
    >>> from terraproof import orchestrator_agent
    >>> # Use with ADK runner for full forensic analysis
    >>>
    >>> from terraproof import ocr_agent, gis_agent, registry_agent, scoring_agent
    >>> # Use individual agents for targeted analysis
"""

__version__ = "0.1.0"
__author__ = "TerraProof Team"

# Import individual agents
from terraproof.ocr_agent import ocr_agent
from terraproof.gis_agent import gis_agent
from terraproof.registry_agent import registry_agent
from terraproof.scoring_agent import scoring_agent

# Import orchestrator and pipeline
from terraproof.orchestrator_agent import (
    orchestrator_agent,
    sequential_pipeline,
    root_agent,
)

__all__ = [
    "__version__",
    # Individual agents
    "ocr_agent",
    "gis_agent",
    "registry_agent",
    "scoring_agent",
    # Orchestrator
    "orchestrator_agent",
    "sequential_pipeline",
    "root_agent",
]
