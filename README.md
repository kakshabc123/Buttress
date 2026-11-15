# Buttress

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](https://www.python.org/)
[![Code Style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**Buttress** is an enterprise-grade Python architecture analysis and enforcement platform. It unifies relationship-based architectural contracts (Import Linter) and explicit modular boundary policies (Tach) over a single, deterministic, high-performance static analysis engine.

---

## Key Features

- **Unified Architectural Engine:** Seamlessly combines graph contracts (forbidden, protected, layers, independence, acyclic siblings) with modular boundary policies (`depends_on`, `cannot_depend_on`, visibility, public interfaces).
- **100% Static & Safe:** Zero code execution. Python source code is parsed using AST and LibCST without ever importing or executing user files.
- **Precision Import Discovery:** Handles relative imports, PEP 420 namespace packages across multiple source roots, alias re-exports, conditional imports, `TYPE_CHECKING` guards, lazy imports, and `.pyi` type stubs.
- **Deterministic & Immutable:** Analysis builds an immutable `DependencyGraph` snapshot with line-and-column coordinate tracking.
- **Enterprise Diagnostics:** Normalized findings with stable SHA-256 fingerprints, failure guidance, and policy rationale exported to Rich Terminal, Plain Text, JSON, SARIF 2.1.0, Graphviz DOT, and Mermaid diagrams.
- **High-Performance Caching:** Incremental scanning powered by an SQLite metadata index and content-addressed atomic file caches.
- **Developer Workflows:** Includes automatic configuration synchronization (`buttress sync`), gradual adoption baselines (`buttress.baseline.json`), and test-impact analysis via pytest plugin.

---

## Installation

```bash
pip install buttress
```

---

## Quickstart

### 1. Initialize Configuration

Initialize Buttress in your repository. It automatically discovers source roots (`src/` or flat packages) and creates `buttress.toml`:

```bash
buttress init
```

### 2. Scan Project Dependencies

Inspect discovered packages, modules, and import statistics:

```bash
buttress scan
```

### 3. Validate Architecture Contracts

Check your codebase against configured contracts and policies:

```bash
buttress check
```

### 4. Generate Reports

Output structured reports in SARIF, JSON, DOT, or Mermaid:

```bash
buttress report --format sarif --output buttress.sarif
buttress graph --format mermaid
```

---

## Configuration Example

Buttress can be configured via `buttress.toml` or `pyproject.toml` (`[tool.buttress]`):

```toml
[tool.buttress]
source_roots = ["src"]
project_packages = ["myapp"]

# Import Linter style layered architecture
[[tool.buttress.contracts]]
name = "Core Layering"
type = "layers"
containers = ["myapp"]
layers = [
    "interfaces",
    "services",
    "domain",
    "infrastructure",
]
exhaustive = true

# Tach style explicit module policy
[[tool.buttress.modules]]
path = "myapp.domain"
depends_on = []
cannot_depend_on = ["myapp.interfaces", "myapp.infrastructure"]
visibility = ["myapp.*"]
```

---

## Roadmap

Buttress is developed in two major stages:
- **Stage 1 (Current):** Complete core product — full CLI (17 commands), programmatic Python API, import discovery, graph engine, contracts, caching, baselines, and integrations.
- **Stage 2:** Interactive visual frontend, WebGL/SVG dependency canvas, layer diagrams, and visual configuration management.

---

## Documentation

Full architectural specifications and guides are available in [`docs/`](docs/):
- [Architecture & Hexagonal Design](docs/ARCHITECTURE.md)
- [Feature Specification](docs/FEATURES.md)
- [Competitor Parity (Import Linter & Tach)](docs/COMPETITOR_FEATURE_PARITY.md)
- [Import Discovery Engine](docs/IMPORT_DISCOVERY.md)
- [Contract & Policy Semantics](docs/CONTRACTS.md)
- [Configuration Reference](docs/CONFIGURATION.md)
- [CLI Reference](docs/CLI.md)
- [Python API Reference](docs/API.md)
- [Integrations (Pytest, Pre-commit, CI/CD)](docs/INTEGRATIONS.md)
- [Testing & Quality Assurance](docs/TESTING_&_QUALITY.md)
- [Implementation Plan](docs/IMPLEMENTATION_PLAN.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)

---

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.

