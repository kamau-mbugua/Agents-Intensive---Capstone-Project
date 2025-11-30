"""
TerraProof Synthetic Data Generator

Generates realistic test data for the TerraProof forensic system including:
- Synthetic deed documents (text-based)
- Parcel geometry (GeoJSON polygons)
- Registry entries with ownership history
- Test case scenarios for different risk levels

Usage:
    >>> from terraproof.data.synthetic_generator import SyntheticDataGenerator
    >>> generator = SyntheticDataGenerator()
    >>> deed = generator.generate_deed(parcel_id="PLT-2024-TEST-001")
    >>> polygon = generator.generate_polygon(center_lat=36.82, center_lon=-1.29)
"""

import json
import random
import string
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional


# ─────────────────────────────────────────────────────────────────────────────
# Name Generation Data
# ─────────────────────────────────────────────────────────────────────────────

FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker"
]

STREET_NAMES = [
    "Main Street", "Oak Avenue", "Maple Drive", "Cedar Lane", "Pine Road",
    "Elm Street", "Park Boulevard", "River Road", "Lake Drive", "Hill Street",
    "Valley Road", "Forest Lane", "Meadow Way", "Spring Road", "Sunset Boulevard",
    "Sunrise Avenue", "Mountain View", "Ocean Drive", "Garden Path", "Church Street"
]

PROPERTY_TYPES = ["residential", "agricultural", "commercial", "industrial", "mixed_use"]

ENCUMBRANCES = [
    "Agricultural easement",
    "Conservation restriction",
    "Right of way",
    "Utility easement",
    "Drainage easement",
    "Historic preservation restriction",
    "Development restriction",
    "Mining rights reserved",
    "Water rights restriction",
    "Timber rights",
]


class SyntheticDataGenerator:
    """Generator for synthetic TerraProof test data."""

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize the generator.

        Args:
            seed: Random seed for reproducibility
        """
        if seed is not None:
            random.seed(seed)

        self.base_lat = 36.82
        self.base_lon = -1.29
        self.parcel_counter = 0

    def _random_name(self) -> str:
        """Generate a random full name."""
        return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"

    def _random_address(self, parcel_num: int) -> str:
        """Generate a random address."""
        number = random.randint(1, 999)
        street = random.choice(STREET_NAMES)
        return f"{number} {street}, Sample County"

    def _random_date(self, start_year: int = 2018, end_year: int = 2024) -> str:
        """Generate a random date between start_year and end_year."""
        start = datetime(start_year, 1, 1)
        end = datetime(end_year, 12, 31)
        delta = end - start
        random_days = random.randint(0, delta.days)
        date = start + timedelta(days=random_days)
        return date.strftime("%Y-%m-%d")

    def generate_parcel_id(self, year: Optional[int] = None, prefix: str = "PLT") -> str:
        """
        Generate a unique parcel ID.

        Args:
            year: Year for the parcel ID (default: current year)
            prefix: Prefix for parcel ID

        Returns:
            Parcel ID string
        """
        if year is None:
            year = datetime.now().year
        self.parcel_counter += 1
        num = str(self.parcel_counter).zfill(3)
        return f"{prefix}-{year}-{num}"

    def generate_polygon(
        self,
        center_lat: Optional[float] = None,
        center_lon: Optional[float] = None,
        size_sqm: Optional[float] = None,
        irregular: bool = False
    ) -> dict[str, Any]:
        """
        Generate a GeoJSON polygon for a parcel.

        Args:
            center_lat: Center latitude (default: base_lat with offset)
            center_lon: Center longitude (default: base_lon with offset)
            size_sqm: Approximate size in square meters (default: random 1000-15000)
            irregular: Whether to create an irregular polygon

        Returns:
            GeoJSON Polygon geometry
        """
        if center_lat is None:
            center_lat = self.base_lat + random.uniform(-0.05, 0.05)
        if center_lon is None:
            center_lon = self.base_lon + random.uniform(-0.05, 0.05)
        if size_sqm is None:
            size_sqm = random.uniform(1000, 15000)

        # Calculate approximate dimensions (rough conversion)
        # At equator, 1 degree ≈ 111,000m, so 0.001 degree ≈ 111m
        side_m = (size_sqm ** 0.5)
        delta = side_m / 111000  # Convert meters to degrees (approximate)

        if irregular:
            # Create irregular polygon with 5-7 vertices
            num_vertices = random.randint(5, 7)
            coords = []
            for i in range(num_vertices):
                angle = (2 * 3.14159 * i) / num_vertices
                r = delta * random.uniform(0.7, 1.3)
                lat = center_lat + r * (1 + 0.3 * (i % 2))
                lon = center_lon + r * (1 - 0.3 * ((i + 1) % 2))
                coords.append([round(lat, 6), round(lon, 6)])
            coords.append(coords[0])  # Close the polygon
        else:
            # Create simple rectangular polygon
            half_delta = delta / 2
            coords = [
                [round(center_lat - half_delta, 6), round(center_lon - half_delta, 6)],
                [round(center_lat + half_delta, 6), round(center_lon - half_delta, 6)],
                [round(center_lat + half_delta, 6), round(center_lon + half_delta, 6)],
                [round(center_lat - half_delta, 6), round(center_lon + half_delta, 6)],
                [round(center_lat - half_delta, 6), round(center_lon - half_delta, 6)],
            ]

        return {
            "type": "Polygon",
            "coordinates": [coords]
        }

    def generate_owner_history(
        self,
        num_owners: int = 0,
        current_owner: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> list[dict]:
        """
        Generate ownership history for a parcel.

        Args:
            num_owners: Number of previous owners
            current_owner: Name of current owner (for continuity)
            end_date: End date for most recent previous owner

        Returns:
            List of owner history entries
        """
        if num_owners == 0:
            return []

        history = []
        if end_date is None:
            end_date = self._random_date(2023, 2024)

        for i in range(num_owners):
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            # Each previous owner held for 1-5 years
            years_held = random.randint(1, 5)
            start_dt = end_dt - timedelta(days=years_held * 365)

            history.append({
                "name": self._random_name(),
                "start_date": start_dt.strftime("%Y-%m-%d"),
                "end_date": end_date
            })

            # Next iteration uses this start date as end date
            end_date = (start_dt - timedelta(days=1)).strftime("%Y-%m-%d")

        return history

    def generate_registry_entry(
        self,
        parcel_id: Optional[str] = None,
        owner: Optional[str] = None,
        area_sqm: Optional[float] = None,
        property_type: Optional[str] = None,
        status: str = "active",
        has_encumbrances: bool = False,
        num_previous_owners: int = 0
    ) -> dict[str, Any]:
        """
        Generate a complete registry entry for a parcel.

        Args:
            parcel_id: Parcel ID (generated if None)
            owner: Owner name (generated if None)
            area_sqm: Area in square meters (random if None)
            property_type: Type of property (random if None)
            status: Parcel status (active, disputed, inactive)
            has_encumbrances: Whether to add encumbrances
            num_previous_owners: Number of previous owners to generate

        Returns:
            Complete registry entry dictionary
        """
        if parcel_id is None:
            parcel_id = self.generate_parcel_id()
        if owner is None:
            owner = self._random_name()
        if area_sqm is None:
            area_sqm = round(random.uniform(1000, 15000), 1)
        if property_type is None:
            property_type = random.choice(PROPERTY_TYPES)

        area_acres = round(area_sqm / 4046.86, 4)
        registration_date = self._random_date(2019, 2024)
        polygon = self.generate_polygon(size_sqm=area_sqm)

        entry = {
            "parcel_id": parcel_id,
            "owner": owner,
            "area_sqm": area_sqm,
            "area_acres": area_acres,
            "registration_date": registration_date,
            "property_type": property_type,
            "address": self._random_address(self.parcel_counter),
            "coordinates": polygon,
            "status": status,
            "encumbrances": random.sample(ENCUMBRANCES, random.randint(1, 2)) if has_encumbrances else [],
            "owner_history": self.generate_owner_history(num_previous_owners, owner, registration_date)
        }

        if status == "disputed":
            entry["dispute_details"] = {
                "claimants": [owner, self._random_name()],
                "dispute_type": random.choice(["boundary", "ownership", "encroachment"]),
                "filed_date": self._random_date(2023, 2024),
                "case_number": f"DISP-{datetime.now().year}-{random.randint(1000, 9999)}"
            }

        return entry

    def generate_deed_text(
        self,
        parcel_id: str,
        owner: str,
        area_sqm: float,
        property_type: str = "residential",
        address: str = "Sample Address",
        include_coordinates: bool = True,
        coordinates: Optional[list] = None
    ) -> str:
        """
        Generate synthetic deed document text.

        Args:
            parcel_id: Parcel ID
            owner: Owner name
            area_sqm: Area in square meters
            property_type: Type of property
            address: Property address
            include_coordinates: Whether to include coordinate bounds
            coordinates: Optional coordinates to include

        Returns:
            Deed text string
        """
        date = datetime.now().strftime("%B %d, %Y")
        area_acres = area_sqm / 4046.86

        deed_text = f"""
DEED OF PROPERTY

================================================================================

REGISTRATION NUMBER: {parcel_id}
DATE OF REGISTRATION: {date}

================================================================================

PROPERTY DESCRIPTION

This deed certifies the ownership of the following described property:

PARCEL IDENTIFICATION: {parcel_id}

PROPERTY TYPE: {property_type.upper()}

OWNER: {owner}

LOCATION: {address}

AREA: {area_sqm:.2f} square meters ({area_acres:.4f} acres)

"""

        if include_coordinates and coordinates:
            deed_text += """BOUNDARY COORDINATES (WGS84):
"""
            for i, coord in enumerate(coordinates):
                deed_text += f"    Point {i+1}: Latitude {coord[0]:.6f}, Longitude {coord[1]:.6f}\n"

        deed_text += f"""
================================================================================

OWNERSHIP DECLARATION

The undersigned hereby declares that the above-described property is registered
in the name of {owner} as the sole and lawful owner, with all rights,
privileges, and appurtenances thereunto belonging.

This deed is executed in accordance with the Land Registration Act and
supersedes all previous registrations for the above-described parcel.

================================================================================

WITNESS AND SEAL

Registrar of Lands: _______________________

Date: {date}

Official Seal: [SEAL]

================================================================================
"""
        return deed_text

    def generate_test_case(
        self,
        risk_level: str = "CLEAR",
        include_deed: bool = True,
        include_polygon: bool = True
    ) -> dict[str, Any]:
        """
        Generate a complete test case with specified risk level.

        Args:
            risk_level: CLEAR, LOW_RISK, MEDIUM_RISK, HIGH_RISK, or CRITICAL
            include_deed: Whether to include deed text
            include_polygon: Whether to include GeoJSON polygon

        Returns:
            Complete test case dictionary
        """
        parcel_id = self.generate_parcel_id()
        owner = self._random_name()
        area_sqm = round(random.uniform(2000, 10000), 1)
        property_type = random.choice(PROPERTY_TYPES)

        # Base registry entry
        registry = self.generate_registry_entry(
            parcel_id=parcel_id,
            owner=owner,
            area_sqm=area_sqm,
            property_type=property_type,
            status="active" if risk_level in ["CLEAR", "LOW_RISK"] else "active",
            has_encumbrances=risk_level in ["LOW_RISK", "MEDIUM_RISK"],
            num_previous_owners=random.randint(0, 2)
        )

        # Configure based on risk level
        if risk_level == "CLEAR":
            # Perfect match scenario
            claimed_owner = owner
            claimed_area = area_sqm
            area_discrepancy = 0

        elif risk_level == "LOW_RISK":
            # Minor discrepancies
            claimed_owner = owner
            area_discrepancy = random.uniform(1, 5)
            claimed_area = area_sqm * (1 + area_discrepancy / 100)

        elif risk_level == "MEDIUM_RISK":
            # Moderate issues
            claimed_owner = owner
            area_discrepancy = random.uniform(5, 15)
            claimed_area = area_sqm * (1 + area_discrepancy / 100)

        elif risk_level == "HIGH_RISK":
            # Significant problems
            # Slightly different owner name
            claimed_owner = owner.split()[0] + " " + random.choice(LAST_NAMES)
            area_discrepancy = random.uniform(15, 25)
            claimed_area = area_sqm * (1 + area_discrepancy / 100)

        else:  # CRITICAL
            # Major disputes
            registry["status"] = "disputed"
            registry["dispute_details"] = {
                "claimants": [owner, self._random_name()],
                "dispute_type": "ownership",
                "filed_date": self._random_date(2023, 2024),
                "case_number": f"DISP-2024-{random.randint(1000, 9999)}"
            }
            claimed_owner = self._random_name()  # Different owner
            area_discrepancy = random.uniform(25, 50)
            claimed_area = area_sqm * (1 + area_discrepancy / 100)

        test_case = {
            "case_id": f"TEST-{parcel_id}",
            "expected_risk_level": risk_level,
            "parcel_id": parcel_id,
            "registry_entry": registry,
            "claims": {
                "claimed_owner": claimed_owner,
                "claimed_area_sqm": round(claimed_area, 1),
                "area_discrepancy_percent": round(area_discrepancy, 2)
            },
            "expected_issues": []
        }

        # Add expected issues
        if risk_level == "LOW_RISK":
            test_case["expected_issues"].append("minor_area_discrepancy")
        elif risk_level == "MEDIUM_RISK":
            test_case["expected_issues"].extend(["moderate_area_discrepancy", "encumbrance_present"])
        elif risk_level == "HIGH_RISK":
            test_case["expected_issues"].extend(["major_area_discrepancy", "owner_mismatch"])
        elif risk_level == "CRITICAL":
            test_case["expected_issues"].extend(["active_dispute", "owner_mismatch", "major_area_discrepancy"])

        # Add deed text
        if include_deed:
            coords = registry["coordinates"]["coordinates"][0]
            test_case["deed_text"] = self.generate_deed_text(
                parcel_id=parcel_id,
                owner=claimed_owner,  # Use claimed owner (may differ from registry)
                area_sqm=claimed_area,
                property_type=property_type,
                address=registry["address"],
                include_coordinates=True,
                coordinates=coords[:-1]  # Exclude closing point
            )

        # Add polygon
        if include_polygon:
            test_case["polygon"] = registry["coordinates"]

        return test_case

    def generate_test_suite(self, num_cases_per_level: int = 3) -> list[dict]:
        """
        Generate a complete test suite with cases for each risk level.

        Args:
            num_cases_per_level: Number of test cases per risk level

        Returns:
            List of test cases
        """
        risk_levels = ["CLEAR", "LOW_RISK", "MEDIUM_RISK", "HIGH_RISK", "CRITICAL"]
        test_suite = []

        for level in risk_levels:
            for _ in range(num_cases_per_level):
                test_case = self.generate_test_case(risk_level=level)
                test_suite.append(test_case)

        return test_suite


# ─────────────────────────────────────────────────────────────────────────────
# Convenience Functions
# ─────────────────────────────────────────────────────────────────────────────

def generate_sample_deeds(output_dir: Path, num_deeds: int = 5) -> list[Path]:
    """
    Generate sample deed text files.

    Args:
        output_dir: Directory to save deed files
        num_deeds: Number of deeds to generate

    Returns:
        List of created file paths
    """
    generator = SyntheticDataGenerator(seed=42)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    files = []
    for i in range(num_deeds):
        parcel_id = generator.generate_parcel_id()
        owner = generator._random_name()
        area_sqm = random.uniform(2000, 10000)
        polygon = generator.generate_polygon(size_sqm=area_sqm)

        deed_text = generator.generate_deed_text(
            parcel_id=parcel_id,
            owner=owner,
            area_sqm=area_sqm,
            property_type=random.choice(PROPERTY_TYPES),
            address=generator._random_address(i),
            include_coordinates=True,
            coordinates=polygon["coordinates"][0][:-1]
        )

        file_path = output_dir / f"deed_{parcel_id}.txt"
        file_path.write_text(deed_text)
        files.append(file_path)

    return files


def generate_sample_polygons(output_dir: Path, num_polygons: int = 5) -> list[Path]:
    """
    Generate sample GeoJSON polygon files.

    Args:
        output_dir: Directory to save polygon files
        num_polygons: Number of polygons to generate

    Returns:
        List of created file paths
    """
    generator = SyntheticDataGenerator(seed=42)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    files = []
    for i in range(num_polygons):
        parcel_id = generator.generate_parcel_id()
        polygon = generator.generate_polygon(irregular=(i % 2 == 1))

        geojson = {
            "type": "Feature",
            "properties": {
                "parcel_id": parcel_id,
                "generated_at": datetime.now().isoformat()
            },
            "geometry": polygon
        }

        file_path = output_dir / f"polygon_{parcel_id}.geojson"
        file_path.write_text(json.dumps(geojson, indent=2))
        files.append(file_path)

    return files


def generate_extended_registry(output_path: Path, num_entries: int = 20) -> Path:
    """
    Generate an extended mock registry with more entries.

    Args:
        output_path: Path to save the registry JSON
        num_entries: Number of registry entries to generate

    Returns:
        Path to created file
    """
    generator = SyntheticDataGenerator(seed=42)

    parcels = []
    for i in range(num_entries):
        # Vary the characteristics
        status = "disputed" if i % 10 == 9 else "active"
        has_encumbrances = i % 3 == 0
        num_owners = i % 4

        entry = generator.generate_registry_entry(
            status=status,
            has_encumbrances=has_encumbrances,
            num_previous_owners=num_owners
        )
        parcels.append(entry)

    registry = {
        "metadata": {
            "source": "TerraProof Synthetic Registry",
            "version": "2.0.0",
            "last_updated": datetime.now().strftime("%Y-%m-%d"),
            "description": "Extended synthetic land registry data for testing",
            "jurisdiction": "Sample County, Sample State",
            "entry_count": len(parcels)
        },
        "parcels": parcels
    }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(registry, indent=2))

    return output_path


if __name__ == "__main__":
    print("=== TerraProof Synthetic Data Generator ===\n")

    # Initialize generator
    generator = SyntheticDataGenerator(seed=42)

    # Generate sample data
    print("1. Generating parcel ID...")
    parcel_id = generator.generate_parcel_id()
    print(f"   Generated: {parcel_id}\n")

    print("2. Generating polygon...")
    polygon = generator.generate_polygon(size_sqm=5000)
    print(f"   Type: {polygon['type']}")
    print(f"   Vertices: {len(polygon['coordinates'][0])}\n")

    print("3. Generating registry entry...")
    entry = generator.generate_registry_entry(
        parcel_id=parcel_id,
        has_encumbrances=True,
        num_previous_owners=2
    )
    print(f"   Parcel: {entry['parcel_id']}")
    print(f"   Owner: {entry['owner']}")
    print(f"   Area: {entry['area_sqm']} sqm")
    print(f"   Previous owners: {len(entry['owner_history'])}\n")

    print("4. Generating test case (HIGH_RISK)...")
    test_case = generator.generate_test_case(risk_level="HIGH_RISK")
    print(f"   Case ID: {test_case['case_id']}")
    print(f"   Expected risk: {test_case['expected_risk_level']}")
    print(f"   Expected issues: {test_case['expected_issues']}\n")

    print("5. Generating deed text...")
    deed = generator.generate_deed_text(
        parcel_id=parcel_id,
        owner="Test Owner",
        area_sqm=5000,
        property_type="residential",
        address="123 Test Street",
        coordinates=polygon["coordinates"][0][:-1]
    )
    print(f"   Deed length: {len(deed)} characters")
    print(f"   First 200 chars:\n{deed[:200]}...\n")

    print("=== Generator Ready ===")
