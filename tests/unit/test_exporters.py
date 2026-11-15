"""Unit tests for DOT, Mermaid, JSON, and SARIF 2.1.0 exporters."""

import json
from pathlib import Path

from buttress.domain.contract import EvaluationSummary
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph
from buttress.domain.module import SourceLocation
from buttress.infrastructure.exporters.dot import export_graphviz_dot
from buttress.infrastructure.exporters.json_export import (
    export_graph_json,
    export_report_json,
)
from buttress.infrastructure.exporters.mermaid import export_mermaid
from buttress.infrastructure.exporters.sarif import export_sarif


class TestExporters:
    def test_dot_export(self, simple_graph: DependencyGraph) -> None:
        dot_str = export_graphviz_dot(simple_graph)
        assert "digraph ButtressDependencyGraph {" in dot_str
        assert '"myapp.interfaces" -> "myapp.services"' in dot_str
        assert '"myapp.services" -> "myapp.domain"' in dot_str
        assert dot_str.endswith("}\n")

    def test_mermaid_export(self, simple_graph: DependencyGraph) -> None:
        mermaid_str = export_mermaid(simple_graph)
        assert "flowchart TD" in mermaid_str
        assert 'm_myapp_interfaces["myapp.interfaces"]' in mermaid_str
        assert "m_myapp_interfaces --> m_myapp_services" in mermaid_str

    def test_json_graph_export(self, simple_graph: DependencyGraph) -> None:
        json_str = export_graph_json(simple_graph)
        data = json.loads(json_str)
        assert data["node_count"] == 4
        assert data["edge_count"] == 3
        assert len(data["nodes"]) == 4

    def test_sarif_export(self) -> None:
        loc = SourceLocation(Path("src/app/core.py"), 42, 5)
        finding = Finding(
            id="viol_01",
            rule_name="LayerCheck",
            contract_type="layers",
            severity=Severity.ERROR,
            message="Layer breach: core cannot import api",
            location=loc,
            import_chain=("app.core", "app.api"),
            rationale="Domain core must remain decoupled from presentation layer.",
            team_owner="Core Architecture",
        )
        summary = EvaluationSummary()

        sarif_str = export_sarif([finding])
        data = json.loads(sarif_str)

        assert data["version"] == "2.1.0"
        assert len(data["runs"]) == 1
        driver = data["runs"][0]["tool"]["driver"]
        assert driver["name"] == "buttress"
        assert len(driver["rules"]) == 1
        assert driver["rules"][0]["id"] == "LayerCheck"

        results = data["runs"][0]["results"]
        assert len(results) == 1
        res = results[0]
        assert res["ruleId"] == "LayerCheck"
        assert res["level"] == "error"
        assert res["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == "src/app/core.py"
        assert res["locations"][0]["physicalLocation"]["region"]["startLine"] == 42

