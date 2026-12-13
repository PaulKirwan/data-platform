"""D4 contract reference validation (v1.4).

Validates `d4.contracts.yaml`: identity, kind, local path or external URI,
version, owner, and architecture references. v1.4 does not parse contract
contents or assess compatibility; those are v1.5 adapters.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from d4_governed import (  # noqa: E402
    ArchitectureContext,
    Finding,
    GovernedError,
    collect_architecture,
    emit_json,
    findings_summary,
    load_yaml,
    print_findings,
    validate_artifact,
)

CONTRACTS_VERSION = "1.0"
CONTRACTS_FILENAME = "d4.contracts.yaml"


@dataclass(frozen=True)
class Contract:
    id: str
    kind: str
    path: Optional[Path]
    uri: Optional[str]
    version: str
    owner: str
    description: str
    applies_to: tuple[str, ...]


@dataclass
class ContractsFile:
    path: Path
    contracts: Dict[str, Contract]


def load_contracts(path: str | Path) -> ContractsFile:
    resolved = Path(path).expanduser().resolve()
    data = load_yaml(resolved, code="D4-G010")
    findings = validate_artifact(
        data, "d4-contracts.schema.json", resolved, "D4-G010")
    errors = [finding for finding in findings if finding.severity == "error"]
    if errors:
        raise GovernedError(errors[0].code, errors[0].message, str(resolved))

    version = str(data.get("contracts_version", ""))
    if version.split(".", 1)[0] != CONTRACTS_VERSION.split(".", 1)[0]:
        raise GovernedError(
            "D4-G010",
            f"{resolved}: contracts_version {version!r}; expected "
            f"{CONTRACTS_VERSION}",
            str(resolved),
        )

    base = resolved.parent
    contracts: Dict[str, Contract] = {}
    for index, entry in enumerate(data.get("contracts", [])):
        contract_id = entry["id"]
        if contract_id in contracts:
            raise GovernedError(
                "D4-G010",
                f"{resolved}: duplicate contract id {contract_id!r}",
                str(resolved),
            )
        raw_path = entry.get("path")
        contract_path: Optional[Path] = None
        if raw_path is not None:
            candidate = Path(raw_path).expanduser()
            if not candidate.is_absolute():
                candidate = base / candidate
            contract_path = candidate.resolve()
        contracts[contract_id] = Contract(
            id=contract_id,
            kind=entry["kind"],
            path=contract_path,
            uri=entry.get("uri"),
            version=entry["version"],
            owner=entry["owner"],
            description=entry.get("description", ""),
            applies_to=tuple(entry.get("applies_to", []) or []),
        )
    return ContractsFile(resolved, contracts)


def validate_contracts(contracts: ContractsFile,
                       context: Optional[ArchitectureContext]) -> List[Finding]:
    findings: List[Finding] = []
    seen_paths: Dict[Path, str] = {}
    for contract in contracts.contracts.values():
        if contract.path is not None:
            if not contract.path.is_file():
                findings.append(Finding(
                    "D4-G011",
                    "error",
                    f"{contract.id}: contract file not found: {contract.path}",
                    str(contracts.path),
                    contract.id,
                ))
            elif contract.path in seen_paths:
                findings.append(Finding(
                    "D4-G013",
                    "warning",
                    f"{contract.id} and {seen_paths[contract.path]} reference "
                    f"the same contract file: {contract.path}",
                    str(contracts.path),
                    contract.id,
                ))
            else:
                seen_paths[contract.path] = contract.id
        if contract.uri is not None and not contract.uri.startswith(
                ("http://", "https://")):
            findings.append(Finding(
                "D4-G014",
                "warning",
                f"{contract.id}: external URI uses a non-HTTP scheme: "
                f"{contract.uri}",
                str(contracts.path),
                contract.id,
            ))
        if contract.applies_to and context is None:
            findings.append(Finding(
                "D4-G012",
                "error",
                f"{contract.id}: applies_to requires at least one --arch",
                str(contracts.path),
                contract.id,
            ))
        if context is not None:
            for reference in contract.applies_to:
                if not context.has(reference):
                    findings.append(Finding(
                        "D4-G012",
                        "error",
                        f"{contract.id}: applies_to references unknown "
                        f"architecture element {reference}",
                        str(contracts.path),
                        contract.id,
                    ))
    return findings


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="d4_contracts.py",
        description="Validate D4 contract references (v1.4)",
    )
    parser.add_argument("--version", action="version",
                        version="d4-contracts/1.4.0")
    sub = parser.add_subparsers(dest="command")
    validate = sub.add_parser("validate", help="validate d4.contracts.yaml")
    validate.add_argument("--contracts", required=True)
    validate.add_argument("--arch", action="append", default=[],
                          help="architecture sidecar; repeat for each system")
    validate.add_argument("--strict", action="store_true",
                          help="fail on warnings")
    validate.add_argument("--json", action="store_true")
    validate.add_argument("--out", default=None)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command != "validate":
        parser.print_help(sys.stderr)
        return 2
    try:
        contracts = load_contracts(args.contracts)
        context = collect_architecture(args.arch) if args.arch else None
    except GovernedError as exc:
        print(f"[{exc.code}] {exc.message}", file=sys.stderr)
        return 2

    findings = validate_contracts(contracts, context)
    summary = findings_summary(findings)
    failed = summary["errors"] > 0 or (args.strict and summary["warnings"] > 0)
    payload = {
        "status": "findings" if failed else "ok",
        "contracts": len(contracts.contracts),
        "findings": [finding.to_dict() for finding in findings],
        "summary": summary,
    }
    if args.json:
        emit_json(payload, args.out)
    else:
        print(f"contracts: {len(contracts.contracts)}")
        print(f"errors: {summary['errors']}  warnings: {summary['warnings']}")
        print_findings(findings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
