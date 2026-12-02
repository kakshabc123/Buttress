"""OASIS SARIF 2.1.0 static analysis report exporter.

Integrates with GitHub Code Scanning, GitLab CI, and SARIF viewers.
"""

from __future__ import annotations

import json
from typing import Any, Sequence

from buttress.domain.finding import Finding, Severity
from buttress.domain.module import SourceLocation
from buttress.version import __version__

SARIF_SCHEMA_URI = (
    "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json"
)


def _map_severity_to_sarif_level(severity: Severity) -> str:
    """Map Buttress Severity to SARIF 2.1.0 level."""
    if severity == Severity.ERROR:
        return "error"
    if severity == Severity.WARNING:
        return "warning"
    return "note"


def _build_physical_location(location: SourceLocation) -> dict[str, Any]:
    """Build an OASIS SARIF 2.1.0 physicalLocation object from a SourceLocation."""
    region: dict[str, Any] = {
        "startLine": max(1, location.line),
        "startColumn": max(1, location.column + 1),
        "endLine": max(1, location.end_line or location.line),
    }
    if location.end_column is not None:
        region["endColumn"] = max(1, location.end_column + 1)
    return {
        "artifactLocation": {
            "uri": location.file_path.as_posix(),
        },
        "region": region,
    }


def export_sarif(findings: Sequence[Finding], *, indent: int = 2) -> str:
    """Convert a sequence of Finding objects into an OASIS SARIF 2.1.0 JSON string."""
    # Deduplicate and register rule definitions
    rules_map: dict[str, dict[str, Any]] = {}
    sarif_results: list[dict[str, Any]] = []

    for finding in findings:
        rule_id = finding.rule_name
        if rule_id not in rules_map:
            rules_map[rule_id] = {
                "id": rule_id,
                "name": rule_id,
                "shortDescription": {"text": f"Architectural contract rule '{rule_id}'"},
                "fullDescription": {"text": finding.rationale or f"Enforces {finding.contract_type} contract."},
                "helpUri": "https://github.com/v3ravani/buttress",
                "properties": {
                    "contractType": finding.contract_type,
                    "teamOwner": finding.team_owner,
                },
            }

        result_obj: dict[str, Any] = {
            "ruleId": rule_id,
            "level": _map_severity_to_sarif_level(finding.severity),
            "message": {"text": finding.message},
            "partialFingerprints": {
                "primary": finding.fingerprint,
            },
        }

        if finding.location:
            result_obj["locations"] = [
                {
                    "physicalLocation": _build_physical_location(finding.location),
                }
            ]

        # Add import chain as code flow if present
        if finding.import_chain and len(finding.import_chain) > 1:
            thread_flow_steps = []
            for idx, mod in enumerate(finding.import_chain):
                step_location: dict[str, Any] = {
                    "message": {"text": f"Module: {mod}"},
                }
                if idx == 0 and finding.location:
                    step_location["physicalLocation"] = _build_physical_location(finding.location)
                thread_flow_steps.append({
                    "executionOrder": idx + 1,
                    "location": step_location,
                })
            result_obj["codeFlows"] = [
                {
                    "message": {"text": "Import chain leading to violation"},
                    "threadFlows": [{"locations": thread_flow_steps}],
                }
            ]

        sarif_results.append(result_obj)

    sarif_payload: dict[str, Any] = {
        "$schema": SARIF_SCHEMA_URI,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "buttress",
                        "version": __version__,
                        "informationUri": "https://github.com/v3ravani/buttress",
                        "rules": list(rules_map.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }

    return json.dumps(sarif_payload, indent=indent)

