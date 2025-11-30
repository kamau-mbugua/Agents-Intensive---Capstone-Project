"""
TerraProof Data Module

Mock data and synthetic generation for testing the TerraProof system.

Components:
    - mock_registry.json: Sample land registry data (10 parcels)
    - extended_registry.json: Extended registry data (20 parcels)
    - test_cases.json: Evaluation test cases for all risk levels
    - sample_deeds/: Sample deed text documents
    - sample_polygons/: Sample GeoJSON polygon files
    - synthetic_generator.py: Data generation utilities

Usage:
    >>> from terraproof.data.synthetic_generator import SyntheticDataGenerator
    >>> generator = SyntheticDataGenerator()
    >>> test_case = generator.generate_test_case(risk_level="HIGH_RISK")
"""

from pathlib import Path

# Data directory path
DATA_DIR = Path(__file__).parent

# Data file paths
MOCK_REGISTRY_PATH = DATA_DIR / "mock_registry.json"
EXTENDED_REGISTRY_PATH = DATA_DIR / "extended_registry.json"
TEST_CASES_PATH = DATA_DIR / "test_cases.json"
SAMPLE_DEEDS_DIR = DATA_DIR / "sample_deeds"
SAMPLE_POLYGONS_DIR = DATA_DIR / "sample_polygons"

__all__ = [
    "DATA_DIR",
    "MOCK_REGISTRY_PATH",
    "EXTENDED_REGISTRY_PATH",
    "TEST_CASES_PATH",
    "SAMPLE_DEEDS_DIR",
    "SAMPLE_POLYGONS_DIR",
]
