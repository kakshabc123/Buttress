"""JSON Schema generator for Buttress configuration.

Enables autocompletion and hover documentation in IDEs (VS Code, PyCharm, etc.).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from buttress.configuration.models import ButtressConfig


def generate_json_schema() -> dict[str, Any]:
    """Generate the official JSON Schema dictionary for Buttress configuration."""
    return ButtressConfig.model_json_schema()


def export_json_schema(output_path: Path) -> None:
    """Write the JSON Schema to an output file formatted with indent."""
    schema = generate_json_schema()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")

