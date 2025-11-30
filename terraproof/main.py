"""
TerraProof Main Entry Point

Command-line interface for the TerraProof property forensic system.

Modes:
    - Interactive: Conversational agent interaction
    - Batch: Process multiple cases from file
    - Single: Process a single case
    - Evaluate: Run evaluation suite

Usage:
    # Interactive mode
    python -m terraproof.main --interactive

    # Single case processing
    python -m terraproof.main --parcel PLT-2024-001

    # Batch processing
    python -m terraproof.main --batch cases.json

    # Run evaluations
    python -m terraproof.main --evaluate
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from terraproof.observability import setup_logging, get_logger, ForensicTracePlugin, MetricsPlugin
from terraproof.data import MOCK_REGISTRY_PATH, TEST_CASES_PATH


logger = get_logger("terraproof.main")


# ─────────────────────────────────────────────────────────────────────────────
# Banner and Display
# ─────────────────────────────────────────────────────────────────────────────

def print_banner():
    """Print the TerraProof banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║   ████████╗███████╗██████╗ ██████╗  █████╗ ██████╗ ██████╗  ██████╗  ██████╗ ██╗ ║
║   ╚══██╔══╝██╔════╝██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔══██╗██╔═══██╗██╔═══██╗██║ ║
║      ██║   █████╗  ██████╔╝██████╔╝███████║██████╔╝██████╔╝██║   ██║██║   ██║██║ ║
║      ██║   ██╔══╝  ██╔══██╗██╔══██╗██╔══██║██╔═══╝ ██╔══██╗██║   ██║██║   ██║██║ ║
║      ██║   ███████╗██║  ██║██║  ██║██║  ██║██║     ██║  ██║╚██████╔╝╚██████╔╝██║ ║
║      ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝  ╚═╝ ╚═════╝  ╚═════╝ ╚═╝ ║
║                                                                              ║
║                    AI-Powered Property Forensic System                       ║
║                    Built with Google Agent Development Kit                   ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def print_help_menu():
    """Print interactive help menu."""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║  TerraProof Interactive Commands                                 ║
╠══════════════════════════════════════════════════════════════════╣
║  process <parcel_id>  - Process a single parcel                  ║
║  batch <file>         - Process multiple cases from JSON file    ║
║  search <query>       - Search case memories                     ║
║  status               - Show system status                       ║
║  metrics              - Display collected metrics                ║
║  help                 - Show this help menu                      ║
║  quit / exit          - Exit the application                     ║
╚══════════════════════════════════════════════════════════════════╝
""")


# ─────────────────────────────────────────────────────────────────────────────
# Agent Runner
# ─────────────────────────────────────────────────────────────────────────────

class TerraProofRunner:
    """
    Main runner for TerraProof operations.

    Handles agent initialization, execution, and result collection.
    """

    def __init__(
        self,
        verbose: bool = False,
        log_file: Optional[str] = None,
        enable_tracing: bool = True
    ):
        """
        Initialize the TerraProof runner.

        Args:
            verbose: Enable verbose output
            log_file: Optional log file path
            enable_tracing: Enable forensic tracing
        """
        self.verbose = verbose
        self.log_file = log_file
        self.enable_tracing = enable_tracing

        # Initialize plugins
        self.trace_plugin = ForensicTracePlugin() if enable_tracing else None
        self.metrics_plugin = MetricsPlugin()

        # Session state
        self.session_id = f"SESSION-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.cases_processed = 0
        self.start_time = datetime.now()

        # Setup logging
        log_level = "DEBUG" if verbose else "INFO"
        setup_logging(
            level=log_level,
            log_file=log_file,
            forensic_format=True
        )

        logger.info(f"TerraProof session started: {self.session_id}")

    async def initialize(self) -> bool:
        """
        Initialize the agent system.

        Returns:
            True if initialization successful
        """
        try:
            # Import agents (lazy import to avoid circular dependencies)
            from terraproof import orchestrator_agent

            self.agent = orchestrator_agent

            logger.info("Agent system initialized successfully")
            return True

        except ImportError as e:
            logger.error(f"Failed to import agents: {e}")
            logger.info("Running in limited mode (tools only)")
            self.agent = None
            return True

        except Exception as e:
            logger.error(f"Failed to initialize agent system: {e}")
            return False

    async def process_case(
        self,
        parcel_id: str,
        deed_content: Optional[str] = None,
        polygon: Optional[dict] = None
    ) -> dict[str, Any]:
        """
        Process a single case.

        Args:
            parcel_id: The parcel ID to process
            deed_content: Optional deed text content
            polygon: Optional GeoJSON polygon

        Returns:
            Processing result dictionary
        """
        case_id = f"CASE-{parcel_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        start_time = datetime.now()

        logger.info(f"Processing case: {case_id}")

        try:
            # Import tools
            from terraproof.tools import (
                lookup_parcel,
                extract_text_from_deed,
                validate_polygon,
                check_boundary_conflicts,
                calculate_conflict_score,
                generate_evidence_summary,
            )
            from terraproof.memory import save_case_memory

            # Step 1: Registry Lookup
            registry_result = lookup_parcel(parcel_id=parcel_id)
            if self.verbose:
                print(f"  📋 Registry lookup: {registry_result['status']}")

            # Step 2: OCR Extraction (if deed content provided)
            ocr_result = None
            if deed_content:
                ocr_result = extract_text_from_deed(deed_content=deed_content)
                if self.verbose:
                    print(f"  📄 OCR extraction: {ocr_result['status']}")

            # Step 3: Polygon Validation (if polygon provided)
            gis_result = None
            conflict_result = None
            if polygon:
                gis_result = validate_polygon(geometry=polygon)
                if self.verbose:
                    print(f"  🗺️  Polygon validation: {gis_result['status']}")

                conflict_result = check_boundary_conflicts(
                    geometry=polygon,
                    neighbor_geometries=[]
                )
                if self.verbose:
                    print(f"  🔍 Conflict check: {conflict_result['status']}")

            # Step 4: Calculate Score
            # Check if parcel was actually found (not just API success)
            registry_found = (
                registry_result.get("status") == "success" and
                registry_result.get("data", {}).get("found", False)
            )

            evidence = {
                "registry_match": registry_found,
                "boundary_valid": gis_result.get("is_valid", True) if gis_result else True,
                "has_conflicts": conflict_result.get("has_conflicts", False) if conflict_result else False,
                "deed_verified": ocr_result.get("status") == "success" if ocr_result else True,
            }
            score_result = calculate_conflict_score(evidence=evidence)
            if self.verbose:
                print(f"  📊 Score calculation: {score_result['status']}")

            # Step 5: Generate Summary
            case_data = {
                "case_id": case_id,
                "parcel_id": parcel_id,
                "registry": registry_result,
                "ocr": ocr_result,
                "gis": gis_result,
                "conflicts": conflict_result,
                "score": score_result,
                "timestamp": datetime.now().isoformat(),
            }
            summary_result = generate_evidence_summary(case_data=case_data)

            # Step 6: Save to Memory
            memory_result = save_case_memory(case_id=case_id, memory=case_data)

            duration = (datetime.now() - start_time).total_seconds()
            self.cases_processed += 1

            result = {
                "status": "success",
                "case_id": case_id,
                "parcel_id": parcel_id,
                "verdict": score_result.get("risk_level", "UNKNOWN"),
                "confidence": score_result.get("confidence", 0.0),
                "duration_seconds": duration,
                "summary": summary_result.get("summary", ""),
                "evidence": case_data,
            }

            logger.info(f"Case {case_id} processed: {result['verdict']} ({result['confidence']:.0%})")
            return result

        except Exception as e:
            logger.error(f"Error processing case {case_id}: {e}")
            return {
                "status": "error",
                "case_id": case_id,
                "parcel_id": parcel_id,
                "error": str(e),
            }

    async def process_batch(self, batch_file: str) -> list[dict[str, Any]]:
        """
        Process multiple cases from a batch file.

        Args:
            batch_file: Path to JSON file with cases

        Returns:
            List of processing results
        """
        with open(batch_file) as f:
            batch_data = json.load(f)

        cases = batch_data.get("cases", batch_data.get("test_cases", []))
        results = []

        print(f"\n📦 Processing batch: {len(cases)} cases")
        print("=" * 60)

        for i, case in enumerate(cases, 1):
            print(f"\n[{i}/{len(cases)}] Processing {case.get('parcel_id', 'unknown')}...")

            result = await self.process_case(
                parcel_id=case.get("parcel_id", f"BATCH-{i}"),
                deed_content=case.get("deed_text"),
                polygon=case.get("polygon"),
            )
            results.append(result)

            # Print result
            status = "✅" if result["status"] == "success" else "❌"
            print(f"  {status} {result.get('verdict', 'ERROR')}: {result.get('confidence', 0):.0%}")

        # Print summary
        success_count = sum(1 for r in results if r["status"] == "success")
        print("\n" + "=" * 60)
        print(f"📊 Batch Complete: {success_count}/{len(cases)} successful")

        return results

    def get_status(self) -> dict[str, Any]:
        """Get current system status."""
        uptime = (datetime.now() - self.start_time).total_seconds()

        return {
            "session_id": self.session_id,
            "uptime_seconds": uptime,
            "cases_processed": self.cases_processed,
            "agent_loaded": self.agent is not None,
            "tracing_enabled": self.enable_tracing,
        }

    def get_metrics(self) -> dict[str, Any]:
        """Get collected metrics."""
        return self.metrics_plugin.get_metrics() if self.metrics_plugin else {}


# ─────────────────────────────────────────────────────────────────────────────
# Interactive Mode
# ─────────────────────────────────────────────────────────────────────────────

async def run_interactive(runner: TerraProofRunner):
    """Run interactive mode."""
    print_banner()
    print("\nWelcome to TerraProof Interactive Mode!")
    print("Type 'help' for available commands.\n")

    while True:
        try:
            user_input = input("terraproof> ").strip()

            if not user_input:
                continue

            parts = user_input.split(maxsplit=1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""

            if command in ("quit", "exit", "q"):
                print("\nGoodbye! Session metrics:")
                status = runner.get_status()
                print(f"  Cases processed: {status['cases_processed']}")
                print(f"  Session duration: {status['uptime_seconds']:.1f}s")
                break

            elif command == "help":
                print_help_menu()

            elif command == "status":
                status = runner.get_status()
                print("\n📊 System Status:")
                for key, value in status.items():
                    print(f"  {key}: {value}")
                print()

            elif command == "metrics":
                metrics = runner.get_metrics()
                print("\n📈 Metrics:")
                print(json.dumps(metrics, indent=2, default=str))
                print()

            elif command == "process":
                if not args:
                    print("Usage: process <parcel_id>")
                    continue

                result = await runner.process_case(parcel_id=args)
                print(f"\n📋 Result: {result['verdict']} ({result.get('confidence', 0):.0%})")
                if result.get("summary"):
                    print(f"   Summary: {result['summary'][:200]}...")
                print()

            elif command == "batch":
                if not args:
                    print("Usage: batch <file.json>")
                    continue

                if not Path(args).exists():
                    print(f"File not found: {args}")
                    continue

                await runner.process_batch(args)

            elif command == "search":
                from terraproof.memory import search_case_memories
                result = search_case_memories(query=args or "")
                print(f"\n🔍 Search Results:")
                for match in result.get("matches", [])[:5]:
                    print(f"  - {match}")
                print()

            else:
                print(f"Unknown command: {command}")
                print("Type 'help' for available commands.")

        except KeyboardInterrupt:
            print("\n\nUse 'quit' to exit.")

        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"Error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# CLI Interface
# ─────────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="TerraProof - AI-Powered Property Forensic System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Interactive mode:
    python -m terraproof.main --interactive

  Process single parcel:
    python -m terraproof.main --parcel PLT-2024-001

  Batch processing:
    python -m terraproof.main --batch cases.json --output results.json

  Run evaluation suite:
    python -m terraproof.main --evaluate

  With verbose logging:
    python -m terraproof.main --parcel PLT-001 -v --log terraproof.log
        """
    )

    # Mode selection
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Run in interactive mode"
    )
    mode_group.add_argument(
        "--parcel", "-p",
        help="Process a single parcel ID"
    )
    mode_group.add_argument(
        "--batch", "-b",
        help="Process cases from JSON file"
    )
    mode_group.add_argument(
        "--evaluate", "-e",
        action="store_true",
        help="Run evaluation suite"
    )

    # Input options
    parser.add_argument(
        "--deed",
        help="Path to deed file for OCR extraction"
    )
    parser.add_argument(
        "--polygon",
        help="Path to GeoJSON polygon file"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        help="Output file for results (JSON)"
    )
    parser.add_argument(
        "--format",
        choices=["json", "text", "table"],
        default="text",
        help="Output format (default: text)"
    )

    # Logging options
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "--log",
        help="Log file path"
    )
    parser.add_argument(
        "--no-trace",
        action="store_true",
        help="Disable forensic tracing"
    )

    return parser.parse_args()


async def main_async(args: argparse.Namespace) -> int:
    """Async main function."""
    # Create runner
    runner = TerraProofRunner(
        verbose=args.verbose,
        log_file=args.log,
        enable_tracing=not args.no_trace
    )

    # Initialize
    if not await runner.initialize():
        print("Failed to initialize TerraProof. Check logs for details.")
        return 1

    # Execute based on mode
    if args.interactive:
        await run_interactive(runner)
        return 0

    elif args.parcel:
        # Load optional inputs
        deed_content = None
        polygon = None

        if args.deed and Path(args.deed).exists():
            deed_content = Path(args.deed).read_text()

        if args.polygon and Path(args.polygon).exists():
            with open(args.polygon) as f:
                polygon = json.load(f)

        # Process single case
        result = await runner.process_case(
            parcel_id=args.parcel,
            deed_content=deed_content,
            polygon=polygon
        )

        # Output result
        if args.format == "json":
            output = json.dumps(result, indent=2, default=str)
        else:
            output = f"""
TerraProof Analysis Result
==========================
Case ID:    {result.get('case_id', 'N/A')}
Parcel ID:  {result.get('parcel_id', 'N/A')}
Verdict:    {result.get('verdict', 'N/A')}
Confidence: {result.get('confidence', 0):.0%}
Duration:   {result.get('duration_seconds', 0):.2f}s
"""

        print(output)

        if args.output:
            Path(args.output).write_text(
                json.dumps(result, indent=2, default=str)
            )

        return 0 if result["status"] == "success" else 1

    elif args.batch:
        results = await runner.process_batch(args.batch)

        if args.output:
            Path(args.output).write_text(
                json.dumps(results, indent=2, default=str)
            )

        failed = sum(1 for r in results if r["status"] != "success")
        return 1 if failed > 0 else 0

    elif args.evaluate:
        from terraproof.evaluation.runner import EvaluationRunner
        from terraproof.evaluation import EVALSET_PATH, TEST_CONFIG_PATH

        eval_runner = EvaluationRunner(
            evalset_path=str(EVALSET_PATH),
            config_path=str(TEST_CONFIG_PATH),
            output_path=args.output,
            verbose=args.verbose
        )

        results = await eval_runner.run_all()
        eval_runner.print_summary()

        return 1 if results["summary"].get("failed", 0) > 0 else 0

    else:
        # Default to interactive mode
        await run_interactive(runner)
        return 0


def main() -> int:
    """Main entry point."""
    args = parse_args()

    try:
        return asyncio.run(main_async(args))
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
