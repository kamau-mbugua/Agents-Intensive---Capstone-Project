# TerraProof

> AI-Driven Property Forensic and Conflict-Detection System

Built with Google's **Agent Development Kit (ADK)**, TerraProof orchestrates multiple specialized AI agents to process scanned deeds, validate parcel geometry, cross-reference registry data, and produce comprehensive forensic reports with complete evidence traces.

---

## Features

- **Multi-Agent Architecture**: Orchestrated pipeline with specialized agents for OCR, GIS, Registry, and Scoring
- **Document Processing**: Extract structured data from scanned deeds (PDF, JPG, PNG)
- **Spatial Analysis**: Validate polygon topology, calculate areas, detect overlaps
- **Registry Matching**: Fuzzy matching against land registry with confidence scoring
- **Conflict Detection**: Risk assessment with verdicts (CLEAR, LOW_RISK, MEDIUM_RISK, HIGH_RISK, CRITICAL)
- **Evidence Tracing**: Complete audit trail for every forensic decision
- **ADK Integration**: Full compatibility with ADK CLI, web interface, and Vertex AI deployment

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR AGENT                           │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  OCR Agent   │  │  GIS Agent   │  │  Registry Agent      │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘  │
│         │                 │                      │              │
│         ▼                 ▼                      ▼              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  ocr_tool    │  │  gis_tool    │  │  registry_tool       │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                    ┌───────────────────┐                        │
│                    │  Scoring Agent    │                        │
│                    └─────────┬─────────┘                        │
│                              ▼                                  │
│                    ┌───────────────────┐                        │
│                    │  Forensic Report  │                        │
│                    └───────────────────┘                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- Tesseract OCR
- Poppler (for PDF processing)

#### System Dependencies

```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr poppler-utils

# macOS
brew install tesseract poppler

# Windows
# Download from:
# - https://github.com/UB-Mannheim/tesseract/wiki
# - https://github.com/oschwartz10612/poppler-windows
```

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/terraproof.git
cd terraproof

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your GOOGLE_API_KEY
```

### Running TerraProof

#### Option 1: ADK CLI

```bash
# Run the agent
adk run terraproof/

# Start web interface
adk web terraproof/

# Start API server
adk api_server terraproof/
```

#### Option 2: Python Script

```bash
python main.py
```

#### Option 3: Interactive Mode

```bash
python main.py --interactive
```

---

## Project Structure

```
terraproof/
├── terraproof/                    # Main package
│   ├── __init__.py
│   ├── orchestrator_agent.py      # Master coordinator
│   ├── ocr_agent.py               # Document extraction
│   ├── gis_agent.py               # Spatial analysis
│   ├── registry_agent.py          # Registry matching
│   ├── scoring_agent.py           # Conflict scoring
│   ├── tools/                     # Custom tools
│   │   ├── ocr_tool.py
│   │   ├── gis_tool.py
│   │   └── registry_tool.py
│   ├── evaluation/                # Testing
│   │   ├── test_agents.py
│   │   └── synthetic_generator.py
│   ├── memory/                    # Memory config
│   │   └── memory_config.py
│   └── data/                      # Sample data
│       ├── mock_registry.json
│       ├── sample_deeds/
│       └── sample_polygons/
├── deployment/                    # Deployment configs
├── main.py                        # Entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

## Usage Example

```python
import asyncio
from terraproof import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

async def analyze_case():
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name="TerraProof",
        session_service=session_service,
    )

    response = await runner.run(
        "Analyze deed for parcel PLT-2024-001 located at /path/to/deed.pdf",
        session_id="case-001",
        user_id="analyst-1",
    )

    print(response)

asyncio.run(analyze_case())
```

---

## Forensic Report Format

TerraProof produces comprehensive JSON reports:

```json
{
  "case_id": "CASE-001",
  "timestamp": "2025-01-15T10:30:00Z",
  "verdict": "CLEAR",
  "confidence": 0.87,
  "risk_factors": [],
  "evidence_trace": [
    {
      "agent": "ocr_agent",
      "action": "extract_text_from_pdf",
      "confidence": 0.92
    },
    {
      "agent": "gis_agent",
      "action": "validate_polygon",
      "result": "valid"
    },
    {
      "agent": "registry_agent",
      "action": "lookup_parcel",
      "match_confidence": 0.95
    }
  ],
  "recommendations": []
}
```

---

## Verdict Levels

| Verdict | Description | Action |
|---------|-------------|--------|
| CLEAR | No conflicts detected | Proceed with transaction |
| LOW_RISK | Minor discrepancies | Review recommended |
| MEDIUM_RISK | Notable issues found | Investigation required |
| HIGH_RISK | Significant conflicts | Legal review required |
| CRITICAL | Major disputes detected | Transaction blocked |

---

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=terraproof

# Run specific test file
pytest terraproof/evaluation/test_agents.py

# Run ADK evaluation
adk eval --agent terraproof --evalset terraproof/evaluation/terraproof.evalset.json
```

---

## Configuration

Environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Gemini API key | Required |
| `TERRAPROOF_ENV` | Environment mode | development |
| `TERRAPROOF_LOG_LEVEL` | Logging level | INFO |
| `GEMINI_MODEL` | Model to use | gemini-2.5-flash-lite |
| `OCR_CONFIDENCE_THRESHOLD` | OCR quality threshold | 0.6 |
| `REGISTRY_MATCH_THRESHOLD` | Fuzzy match threshold | 0.8 |

---

## Deployment

### Vertex AI Agent Engine

```bash
# Build container
gcloud builds submit --tag gcr.io/PROJECT_ID/terraproof:latest

# Deploy
gcloud ai agents create \
  --display-name="TerraProof" \
  --config=deployment/agent_engine_config.json
```

See `deployment/README_DEPLOYMENT.md` for detailed instructions.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- Built with [Google Agent Development Kit (ADK)](https://github.com/google/adk)
- OCR powered by [Tesseract](https://github.com/tesseract-ocr/tesseract)
- Geometry processing by [Shapely](https://shapely.readthedocs.io/)
