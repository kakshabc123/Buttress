"""OASIS SARIF 2.1.0 static analysis report exporter.

Integrates with GitHub Code Scanning, GitLab CI, and SARIF viewers.
"""

from __future__ import annotations

import json
from typing import Any, Sequence

from buttress.domain.finding import Finding, Severity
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
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": finding.location.file_path.as_posix(),
                        },
                        "region": {
                            "startLine": max(1, finding.location.line),
                            "startColumn": max(1, finding.location.column or 1),
                            "endLine": max(1, finding.location.end_line or finding.location.line),
                            **(
                                {"endColumn": max(1, finding.location.end_column)}
                                if finding.location.end_column is not None
                                else {}
                            ),
                        },
                    }
                }
            ]

        # Add import chain as code flow if present
        if finding.import_chain and len(finding.import_chain) > 1:
            thread_flow_steps = []
            for idx, mod in enumerate(finding.import_chain):
                thread_flow_steps.append({
                    "step": idx + 1,
                    "message": {"text": f"Module: {mod}"},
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

