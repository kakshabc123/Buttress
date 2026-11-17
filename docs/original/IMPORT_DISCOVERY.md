# Buttress — Python Import Discovery and Resolution Specification

**Product:** Buttress  
**Document:** Import Discovery and Source Analysis  
**Component:** Core Analysis Engine  
**Stage:** Stage 1  
**Primary Language:** Python  
**Analysis Strategy:** Static Source Analysis  
**Primary Objective:** Accurately discover, classify and resolve Python dependencies without executing the analysed project's source code.

---

# 1. Introduction

Import discovery is the foundation of Buttress.

Its responsibility is to understand how Python modules and packages depend on one another by analysing actual Python source code and relevant project metadata.

Buttress must discover imports, determine their possible targets, understand their execution context, identify source locations and produce normalized dependency relationships.

The resulting information will be consumed by:

- Dependency graph construction.
- Forbidden contracts.
- Protected contracts.
- Layer contracts.
- Independence contracts.
- Acyclic-sibling contracts.
- Explicit dependency enforcement.
- Public-interface enforcement.
- External dependency policies.
- Type-aware dependency policies.
- Circular dependency analysis.
- Test-impact analysis.
- Dead-code candidate discovery.
- Architecture drift detection.
- Dependency reports.
- The future frontend.

The import discovery system must be reliable enough to support all these features without requiring each feature to implement its own import parser.

# 2. Core Objectives

Buttress must:

1. Discover Python modules and packages accurately.
2. Discover supported import statements.
3. Resolve absolute and relative imports.
4. Preserve imported symbol information.
5. Distinguish packages from modules.
6. Support multiple source roots.
7. Support namespace packages.
8. Support multiple workspaces and monorepositories.
9. Identify first-party, third-party and standard-library dependencies.
10. Recognize dynamic import mechanisms where statically resolvable.
11. Distinguish runtime and type-only imports.
12. Recognize conditional and optional imports.
13. Support lazy imports.
14. Analyse `.pyi` stub files.
15. Preserve precise source locations.
16. Handle ambiguous and unresolved imports safely.
17. Avoid executing analysed source code.
18. Support incremental analysis.
19. Support large repositories efficiently.
20. Produce deterministic normalized analysis results.

The scanner must not silently invent relationships or mark incomplete analysis as successful.

---

# 3. Import Discovery Architecture

Import discovery must be implemented as a sequence of independent stages.

## 3.1 Overall pipeline

```text
              PYTHON PROJECT
                    |
                    v
          Project Root Discovery
                    |
                    v
           Source Root Discovery
                    |
                    v
          Python File Inventory
                    |
                    v
           Source File Parsing
                    |
                    v
          Import Statement Extraction
                    |
                    v
            Import Normalization
                    |
                    v
             Import Resolution
                    |
                    v
          Dependency Classification
                    |
                    v
          Source Metadata Enrichment
                    |
                    v
          Normalized Import Records
                    |
                    v
           Dependency Graph Builder
                    |
                    v
              Graph Snapshot
```

Every stage must have a documented interface, clear inputs and outputs, independent tests and defined failure behaviour.

## 3.2 Separation of responsibilities

| Component | Responsibility |
|---|---|
| Project discovery | Identify project and workspace boundaries |
| Source inventory | Discover relevant Python files |
| Parser | Parse source syntax |
| Import extractor | Identify import statements and import calls |
| Normalizer | Convert raw syntax into normalized records |
| Resolver | Identify possible import targets |
| Classifier | Determine dependency categories |
| Metadata analyzer | Enrich symbols, annotations and source positions |
| Graph adapter | Convert normalized dependencies into graph relationships |

The graph engine must not be responsible for discovering source files.

The parser must not execute Python modules.

The resolver must not perform contract evaluation.

---

# 4. Technical Approach and Dependencies

## 4.1 Recommended analysis stack

The initial technical recommendation is:

| Technology | Responsibility | Role |
|---|---|---|
| Grimp | Import graph construction and graph queries | Primary graph backend candidate |
| LibCST | Concrete syntax tree and source metadata | Supplemental source analysis |
| Python AST | Python syntax analysis | Supplemental analyzer |
| importlib metadata | Installed distribution information | External dependency resolution |
| Standard library | Python syntax and module metadata | Supporting utilities |

The complete product must use Buttress-owned normalized models, regardless of which third-party libraries are used internally.

## 4.2 Grimp

Reference:

https://grimp.readthedocs.io/en/stable/

Grimp is a mature Python import graph library and is particularly relevant because Import Linter uses it.

The current Grimp documentation describes:

- Multiple top-level packages.
- External dependency inclusion.
- `TYPE_CHECKING` import exclusion.
- Direct import queries.
- Transitive dependency queries.
- Import-chain discovery.
- Module-tree exploration.
- Source import details.
- Lazy-import information.
- Namespace package support.

Its current stable documentation is for Grimp 3.20.

Buttress should evaluate Grimp as its initial import-graph provider.

However, Grimp must be hidden behind a Buttress adapter.

### Required adapter responsibilities

- Configure package discovery.
- Configure source roots.
- Build the initial import graph.
- Extract source import details.
- Handle namespace-package inputs.
- Normalize graph nodes.
- Normalize dependency relationships.
- Expose relevant graph queries.
- Report backend-specific limitations.

Do not expose Grimp objects directly through the public Buttress API.

### Important limitation

Grimp's documented external-package mode represents imported external modules as squashed graph nodes. It does not recursively analyse the dependencies made by those external modules.

Buttress must preserve this distinction in its external dependency model.

## 4.3 LibCST

Reference:

https://libcst.readthedocs.io/en/latest/metadata.html

Use LibCST where additional source information is required.

Useful capabilities include:

- Exact source positions.
- Import statement structure.
- Scope information.
- Qualified names.
- Name bindings.
- Annotation-related analysis.
- Source-aware metadata.

Its `PositionProvider` supplies line and column positions.

Its `ScopeProvider` and `QualifiedNameProvider` are useful when resolving import aliases and statically identifiable symbol references.

### Important implementation consideration

LibCST's metadata wrapper deep-copies its input tree by default.

This has memory and performance implications when analysing thousands of files.

Buttress must benchmark its parser strategy and avoid constructing unnecessary metadata wrappers or duplicate trees.

Use supplemental LibCST analysis where it provides real value rather than automatically applying every metadata provider to every source file.

## 4.4 Python AST

The standard Python AST can be useful for lightweight analysis.

Use it for:

- Recognizing supported dynamic import expressions.
- Inspecting conditional structures.
- Detecting literal values.
- Detecting type-checking blocks.
- Reading static declarations.
- Extracting metadata without requiring a heavier analysis pass.

AST and LibCST must not produce independent competing dependency graphs.

Their results must normalize into the same internal import representation.

## 4.5 Dependency replacement

The core architecture must allow the graph backend or supplemental parser to be changed in the future.

This is important because Buttress should not become permanently dependent on one external implementation.

---

# 5. Project Discovery

**Priority: Critical**

Before analysing imports, Buttress must understand which files belong to the project.

## 5.1 Project root discovery

Determine the selected project root.

Support:

- Explicit `--root`.
- Current working directory.
- Explicit configuration location.
- Repository root discovery where applicable.
- Workspace roots.

Do not assume the repository root and Python package root are always identical.

## 5.2 Supported project structures

### Standard layout

```text
project/
│
├── pyproject.toml
│
└── app/
    ├── __init__.py
    ├── api.py
    └── services.py
```

### `src/` layout

```text
project/
│
├── pyproject.toml
│
└── src/
    └── app/
        ├── __init__.py
        ├── api.py
        └── services.py
```

### Multiple source roots

```text
project/
│
├── src/
│   └── app/
│
├── plugins/
│   └── plugin_package/
│
└── scripts/
```

### Monorepository

```text
repository/
│
├── pyproject.toml
│
├── packages/
│   ├── core/
│   │   └── src/core/
│   │
│   ├── payments/
│   │   └── src/payments/
│   │
│   └── authentication/
│       └── src/authentication/
│
└── services/
    └── api/
        └── src/api/
```

All supported layouts must be resolved into normalized module identities.

## 5.3 Discovery exclusions

By default, exclude irrelevant generated and environment-specific directories according to documented configuration.

Examples:

```text
.venv/
venv/
__pycache__/
build/
dist/
.pytest_cache/
.mypy_cache/
.ruff_cache/
```

Also support explicit user exclusions.

Do not automatically exclude arbitrary directories merely because they start with an underscore or contain generated-looking files.

Exclusion rules must be visible in diagnostics.

## 5.4 Symbolic links

Define consistent symbolic-link behaviour.

Requirements:

- Do not follow directory symlinks by default.
- Allow explicit opt-in where needed.
- Detect symlink cycles.
- Prevent accidental scanning outside the configured root.
- Avoid duplicate source discovery through multiple paths.
- Preserve the canonical path and displayed relative path.

## 5.5 Duplicate discovery

A file must not be analysed more than once merely because it is reachable through multiple configured source-root paths.

Duplicate detection must use normalized filesystem identity where possible.

---

# 6. Python Module Identification

**Priority: Critical**

The scanner must correctly identify a Python module from its source file.

## 6.1 Regular package

Example:

```text
src/
└── app/
    ├── __init__.py
    └── api.py
```

Identities:

```text
app
app.api
```

## 6.2 Nested packages

```text
src/
└── app/
    ├── __init__.py
    └── services/
        ├── __init__.py
        └── orders.py
```

Identities:

```text
app
app.services
app.services.orders
```

## 6.3 Package initializer

An `__init__.py` file represents the package module itself.

Example:

```text
app/services/__init__.py
```

Module identity:

```text
app.services
```

It must not be represented as an ordinary child module called `app.services.__init__`.

## 6.4 Main module

Recognize:

```text
app/__main__.py
```

As:

```text
app.__main__
```

## 6.5 Single-file module

Recognize:

```text
src/
└── app.py
```

As:

```text
app
```

## 6.6 Script files

Support Python scripts that are not part of importable packages.

Examples:

```text
scripts/deploy.py
tools/generate.py
```

A script must not automatically be treated as an ordinary importable module.

It may be represented as an executable project entry point or analysis scope where configured.

## 6.7 Module identity collisions

Detect cases where two source files map to the same fully qualified module name.

Example:

```text
src-a/app/services.py
src-b/app/services.py
```

If these are not valid namespace portions, report a conflict.

Never silently select whichever file is discovered first.

## 6.8 Canonical module identity

The internal identity should contain enough information to distinguish:

- Fully qualified import name.
- Workspace.
- Source root.
- Source location.
- Package/module status.
- Namespace ownership.

A dotted import name alone is not sufficient for every monorepository scenario.

---

# 7. Namespace Packages

**Priority: Critical**

Reference:

https://peps.python.org/pep-0420/

Namespace packages are an important requirement for enterprise and plugin-based Python projects.

They allow one logical package to be composed of multiple physical package portions.

## 7.1 Basic example

```text
repository/
│
├── packages/
│   ├── authentication/
│   │   └── src/
│   │       └── company/
│   │           └── authentication/
│   │               └── tokens.py
│   │
│   └── payments/
│       └── src/
│           └── company/
│               └── payments/
│                   └── gateway.py
```

Neither `company` directory requires an `__init__.py` for implicit namespace-package behaviour.

Logical modules:

```text
company
company.authentication
company.authentication.tokens

company.payments
company.payments.gateway
```

## 7.2 Requirements

- Discover namespace packages without `__init__.py`.
- Support namespace packages across multiple directories.
- Support namespace packages across different workspaces.
- Support nested namespace packages.
- Preserve all physical namespace portions.
- Identify the source root associated with each portion.
- Support namespace packages containing regular subpackages.
- Handle external namespace packages.
- Handle collisions between namespace portions and regular packages.
- Support graph relationships across namespace portions.
- Avoid assigning one arbitrary filesystem location to a namespace package.

## 7.3 Namespace package identity

A namespace package must be represented as one logical package with multiple physical portions where appropriate.

Its source metadata must retain every relevant location.

A namespace package should not be incorrectly treated as a regular package merely because one portion contains an `__init__.py` deeper in the hierarchy.

The actual import resolution rules must be respected.

## 7.4 Regular package precedence

Python's namespace resolution rules distinguish between regular packages and namespace portions.

Buttress must model that distinction.

If a regular package is found according to the relevant import search rules, the scanner must not automatically merge unrelated namespace-like directories into it.

## 7.5 Dynamic namespace paths

Python namespace package search locations can be recomputed when the parent import path changes.

Buttress should represent the analysis-time set of known portions and the environment used to discover them.

It must not claim that the filesystem analysis necessarily represents every possible runtime path modification.

---

# 8. Import Statement Extraction

**Priority: Critical**

The scanner must recognize all ordinary Python import forms.

## 8.1 Standard module imports

```python
import os
import sys
import requests
import app.database
```

## 8.2 Aliased imports

```python
import app.database as database

import requests as http_client
```

Preserve:

- Original module target.
- Alias.
- Local binding.
- Source location.

The alias must not replace the canonical dependency identity.

## 8.3 From imports

```python
from app.database import connection

from app.services.orders import create_order
```

Preserve:

- Importing package/module.
- Imported symbol names.
- Aliases.
- Possible submodule interpretation.
- Original statement.
- Source location.

## 8.4 Multiple from imports

```python
from app.services.orders import (
    create_order,
    cancel_order,
    OrderService,
)
```

Retain every imported name.

The import statement may create one module dependency but multiple symbol-level import references.

## 8.5 Relative imports

```python
from . import models

from .models import Order

from ..database import connection

from ...services.orders import create_order
```

Resolve relative imports using the importing module's actual package context.

## 8.6 Star imports

```python
from app.utils import *
```

Recognize star imports.

Requirements:

- Record the source package.
- Record that the import uses `*`.
- Inspect statically known exports such as literal `__all__`.
- Preserve uncertainty where the exported members cannot be determined.
- Apply public-interface policies conservatively.
- Do not execute the imported module to expand the star import.

## 8.7 Imports inside functions

```python
def process_payment():

    import app.payments.gateway

    ...
```

These are real imports and must be discovered.

Mark their execution context as function-local or deferred relative to the module body.

They must not automatically be excluded from architectural analysis.

## 8.8 Imports inside classes

```python
class PaymentService:

    import app.payments.models
```

Recognize and preserve the class-body context.

## 8.9 Imports inside nested scopes

Discover imports inside:

- Nested functions.
- Conditional blocks.
- Loops.
- Exception handlers.
- Class bodies.
- Context-managed execution blocks.

Preserve the relevant scope and conditional information where available.

---

# 9. Import Semantics: Module and Symbol Resolution

**Priority: Critical**

One of the most important requirements is not to confuse module imports with symbol imports.

Consider:

```python
from app.services import create_order
```

`create_order` might be:

- A function defined in `app.services`.
- A class re-exported by `app.services`.
- A submodule.
- An attribute supplied by `__getattr__`.
- A dynamically generated attribute.

Buttress must not automatically create this dependency:

```text
app.importer -> app.services.create_order
```

unless that target is established as an actual module.

## 9.1 Normalized import representation

Every import record must separately retain:

- Import statement.
- Base module.
- Imported names.
- Imported aliases.
- Resolved module targets.
- Possible submodule candidates.
- Symbol references.
- Resolution confidence.

## 9.2 Submodule detection

For:

```python
from app.services import orders
```

If `app.services.orders` is an actual discovered module, identify that module as a candidate import target according to Python's import semantics.

If no corresponding module exists, retain the import as a symbol or attribute reference on `app.services`.

## 9.3 Re-exports

Support patterns such as:

```python
# app/services/__init__.py

from .orders import create_order
from .billing import charge_customer
```

This allows the public interface:

```python
from app.services import create_order
```

to be associated with the underlying exported symbol and originating module where statically determinable.

## 9.4 Dynamic package attributes

Support detection of:

```python
def __getattr__(name):
    ...
```

Recognize that module attributes may be provided dynamically.

Do not assume the complete public API can be determined statically in these cases.

Mark the result as partially resolved when needed.

---

# 10. Relative Import Resolution

**Priority: Critical**

Relative import resolution must follow Python's actual package semantics.

## 10.1 Basic example

Given:

```text
app/
└── services/
    ├── __init__.py
    ├── orders.py
    └── payments/
        ├── __init__.py
        └── gateway.py
```

Inside:

```python
# app/services/payments/gateway.py

from .. import orders

from ..orders import create_order
```

Resolve:

```text
app.services.orders
```

## 10.2 Required cases

- One-dot relative imports.
- Multiple-dot imports.
- Package initializer imports.
- Relative imports from nested packages.
- Relative imports using `from . import`.
- Relative imports using `from ..module import`.
- Relative imports from namespace packages.
- Invalid imports escaping the top-level package.
- Ambiguous relative module resolution.

## 10.3 Importing package context

For a regular module:

```text
app/services/orders.py
```

the import package context is generally:

```text
app.services
```

For:

```text
app/services/__init__.py
```

the context is:

```text
app.services
```

Package initializers must not be treated as though they are child modules of their own package.

## 10.4 Invalid relative imports

An import attempting to escape the top-level package must be recorded as unresolved or invalid, with precise diagnostics.

Do not resolve it to an unrelated module merely because a matching file exists elsewhere on disk.

---

# 11. Conditional Import Analysis

**Priority: Critical**

Buttress must identify imports that appear inside conditional branches.

Examples:

```python
if condition:
    import app.module_a
else:
    import app.module_b
```

Both potential relationships must be recorded, alongside their conditions.

## 11.1 Conditional contexts

Support:

- `if` and `elif`.
- `else`.
- `try/except ImportError`.
- Version checks.
- Platform checks.
- Feature flags.
- Environment-dependent branches.
- Optional imports.
- Custom runtime conditionals.

## 11.2 Static condition evaluation

Evaluate only safe, statically understandable expressions.

Examples:

```python
if False:
    import app.unused
```

```python
if sys.version_info >= (3, 12):
    import app.modern
```

```python
if sys.platform == "win32":
    import app.windows
```

Potentially supported expressions include:

- Literal booleans.
- Literal comparisons.
- Recognized `sys.version_info` checks.
- Recognized `sys.platform` checks.
- Recognized `os.name` checks.

Do not execute arbitrary condition expressions.

## 11.3 Unknown conditions

If a branch cannot be evaluated safely:

- Preserve imports from both possible branches.
- Mark them conditional.
- Record the expression.
- Avoid treating one branch as guaranteed.
- Allow policy configuration to decide how conditional imports are evaluated.

## 11.4 Optional dependencies

Example:

```python
try:
    import optional_database
except ImportError:
    optional_database = None
```

Record this as a conditional or optional dependency.

Do not automatically classify it as a required production dependency.

---

# 12. Type-Checking Import Analysis

**Priority: Critical**

References:

- https://docs.python.org/3/library/typing.html
- https://typing.python.org/en/latest/spec/distributing.html

The `typing.TYPE_CHECKING` constant is false at runtime and is assumed to be true by static type checkers.

Buttress must preserve this distinction.

## 12.1 Basic form

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:

    from app.models import User
```

Record:

```text
Importer: current module
Target: app.models
Category: TYPE_CHECKING
Runtime execution: No
Static typing: Yes
```

## 12.2 Qualified form

```python
import typing

if typing.TYPE_CHECKING:

    import app.database
```

Recognize qualified access.

## 12.3 Aliases

```python
from typing import TYPE_CHECKING as TC

if TC:
    import app.schemas
```

Recognize imported aliases where statically established.

## 12.4 Shadowing

Do not treat every variable named `TYPE_CHECKING` as the real typing constant.

Example:

```python
TYPE_CHECKING = True

if TYPE_CHECKING:
    import app.runtime_module
```

This is not equivalent to the standard typing guard.

Use scope and binding analysis to establish the identity of the condition.

If the identity cannot be proven, classify the condition as unknown.

## 12.5 Supported typing modules

Recognize:

- `typing.TYPE_CHECKING`.
- Aliases of the imported constant.
- `typing_extensions.TYPE_CHECKING` where supported.

The recognition rules must be explicit.

## 12.6 Else branches

```python
if TYPE_CHECKING:
    import app.types
else:
    import app.runtime_fallback
```

The first import is type-only.

The second branch is runtime-executed.

Buttress must not exclude both.

## 12.7 Per-module and per-contract behaviour

Support:

- Global type-checking inclusion.
- Global exclusion.
- Separate typing graph.
- Per-module overrides.
- Per-contract overrides.
- Type-only allowances.
- Runtime dependency restrictions.

## 12.8 Annotation-only analysis

Also detect references to imported names in statically identifiable type annotations.

However, annotation usage must not automatically reclassify an ordinary runtime import as a type-only import.

This distinction is mandatory.

---

# 13. Python Stub Files (`.pyi`)

**Priority: Critical**

References:

- https://typing.python.org/en/latest/spec/distributing.html
- https://peps.python.org/pep-0561/

Stub files provide type information separately from runtime implementations.

Buttress must analyse them without treating them as ordinary runtime source modules.

## 13.1 Supported files

```text
app/
├── __init__.py
├── __init__.pyi
├── models.py
├── models.pyi
└── services.pyi
```

Also support stub-only packages where included in the configured analysis scope.

## 13.2 Required functionality

- Discover `.pyi` files.
- Parse stub imports.
- Resolve stub module names.
- Preserve source positions.
- Discover re-exports.
- Detect stub-only packages.
- Identify companion stubs.
- Recognize `py.typed` markers.
- Support partial stub packages where relevant.
- Distinguish runtime and typing dependencies.
- Detect missing or mismatched stubs where configured.

## 13.3 Implementation and stub separation

When both files exist:

```text
app/models.py
app/models.pyi
```

They represent two views of the same logical module.

The `.py` file describes runtime implementation dependencies.

The `.pyi` file describes the published typing interface and its imports.

Buttress must not replace the runtime module with the stub file in its runtime dependency graph.

Maintain a separate typing-analysis view.

## 13.4 Stub-only packages

Support distributions following the `*-stubs` convention.

Example:

```text
requests-stubs/
    __init__.pyi
```

Do not assume that the distribution package name and its import package name are identical.

## 13.5 Stub resolution

Use a documented resolution hierarchy.

Consider:

1. Explicit project stub roots.
2. Companion `.pyi` files.
3. Explicitly installed stub-only packages.
4. Configured typing metadata.
5. Unresolved typing-only modules.

Use the applicable PEP 561 behaviour for supported cases.

## 13.6 Type graph

Maintain a typing dependency graph separately or as a clearly filtered view of the normalized dependency model.

This graph must not be merged indistinguishably with runtime dependencies.

---

# 14. Lazy Import Analysis

**Priority: Critical**

Buttress must support both traditional lazy-import patterns and explicit Python lazy imports.

## 14.1 Function-local imports

```python
def load_payment():

    import app.payments.gateway

    return app.payments.gateway
```

Recognize as a lazy or deferred import relative to module execution.

It remains a real dependency.

## 14.2 `importlib.import_module`

```python
import importlib

module = importlib.import_module(
    "app.payments.gateway"
)
```

Detect supported calls.

## 14.3 Aliased functions

```python
from importlib import import_module

module = import_module("app.authentication")
```

Recognize statically identifiable imported aliases.

## 14.4 Built-in `__import__`

```python
module = __import__("app.payments")
```

Recognize supported calls.

Preserve the `fromlist` and relative-level information where applicable.

## 14.5 Explicit Python lazy imports

Python 3.15 introduces explicit lazy imports under PEP 810.

Examples:

```python
lazy import app.database
```

```python
lazy from app.services import Orders
```

Buttress must recognize this syntax for target Python versions that support it.

It must also support the documented `__lazy_modules__` mechanism where configured:

```python
__lazy_modules__ = [
    "app.database",
    "app.services"
]
```

Recognize that this declaration changes the execution semantics of applicable imports.

## 14.6 Lazy import classification

Store a distinct lazy attribute.

Do not automatically exclude lazy imports.

They remain architectural dependencies even when module loading is deferred.

Support policies that:

- Include lazy imports.
- Analyse them separately.
- Exclude them from selected checks.

## 14.7 Important restrictions

- Lazy import classification must follow the target Python version.
- Unsupported syntax must not be misparsed as ordinary Python.
- Lazy import behaviour must not be guessed from variable names.
- The scanner must not execute source code to test when a lazy import loads.

---

# 15. Dynamic Import Analysis

**Priority: High**

Dynamic imports must be detected whenever their target can be established safely through static analysis.

## 15.1 Recognized mechanisms

Support:

```python
importlib.import_module("app.payments")
```

```python
__import__("app.authentication")
```

```python
from importlib import import_module

import_module("app.services")
```

Also recognize statically established aliases.

## 15.2 Constant string targets

Support:

```python
MODULE = "app.payments"

importlib.import_module(MODULE)
```

Recognize statically evaluable string constants within the relevant scope.

## 15.3 Simple constant expressions

Where safely supported:

```python
MODULE = "app"
TARGET = MODULE + ".payments"

importlib.import_module(TARGET)
```

A limited constant-folding engine may resolve this.

It must not evaluate arbitrary function calls or execute source code.

## 15.4 Relative dynamic imports

Example:

```python
importlib.import_module(
    ".models",
    package="app.services"
)
```

Resolve the target relative to the supplied package context.

## 15.5 Unresolved dynamic imports

Example:

```python
module_name = get_module_from_database()

importlib.import_module(module_name)
```

The target cannot be established statically.

Record:

- Dynamic import location.
- Import mechanism.
- Expression.
- Resolution status.
- Reason for uncertainty.

Do not silently omit it.

## 15.6 Dynamic import categories

Classify:

- Resolved dynamic import.
- Partially resolved dynamic import.
- Unresolved dynamic import.
- Unsupported dynamic import mechanism.

## 15.7 Dynamic import policies

Allow configuration to determine how unresolved dynamic imports affect strictness.

Possible behaviour:

- Informational.
- Warning.
- Analysis error.
- Custom resolver required.

Dynamic imports must never be treated as proven safe simply because static analysis could not resolve them.

## 15.8 Additional plugin-loading mechanisms

Buttress should recognize relevant mechanisms where practical:

- `importlib.metadata.entry_points`.
- Plugin registration patterns.
- `pkgutil.iter_modules`.
- `pkg_resources` entry-point loading.
- Framework-specific plugin declarations when explicitly supported.

These mechanisms do not all represent ordinary import statements.

The scanner must distinguish plugin discovery from confirmed module imports.

A discovered plugin entry point should not be reported as an actual import edge unless the relationship is established.

---

# 16. Source-Level Symbol and Export Analysis

**Priority: High**

This supports public-interface enforcement, re-export analysis and dead-code candidates.

## 16.1 `__all__`

Recognize:

```python
__all__ = [
    "authenticate",
    "create_token"
]
```

Also support straightforward static concatenation and supported assignments where safely resolvable.

## 16.2 Re-exports

Recognize:

```python
from .authentication import authenticate

__all__ = ["authenticate"]
```

Resolve the exported symbol to its originating module where possible.

## 16.3 Public declarations

Collect:

- Classes.
- Functions.
- Module-level variables where statically identifiable.
- Re-exported symbols.
- Submodules.
- Explicit public declarations.

## 16.4 Dynamic exports

Recognize that module-level `__getattr__`, dynamic `__all__` declarations and custom import hooks may create APIs that cannot be fully determined statically.

Report partial information.

Do not claim a public interface is complete when dynamic exports remain unresolved.

## 16.5 Symbol references

Use supported static scope analysis to distinguish:

- Imported names.
- Locally defined names.
- Re-exported names.
- Built-in references.
- Unresolved names.

Do not automatically classify a public symbol as unused simply because it has no internal reference.

---

# 17. External Dependency Resolution

**Priority: Critical**

External imports must be identified accurately.

## 17.1 Dependency classifications

Each resolved target must be classified as one of:

- First-party project module.
- First-party workspace module.
- Namespace package.
- Standard-library module.
- Built-in module.
- Frozen module.
- Third-party installed module.
- Third-party stub.
- Unresolved module.
- Ambiguous module.

Additional metadata should preserve source origin and resolution confidence.

## 17.2 Standard library

Use a Python-version-aware standard-library module inventory.

Do not assume that the standard library of the running interpreter is always the same as the project's configured target interpreter.

Support:

- `sys.stdlib_module_names` for the running interpreter where appropriate.
- Version-specific classification data where required.
- Built-in module information.
- Platform-specific standard-library modules.

A local source module that shadows a standard-library name must be identified.

Do not classify imports solely by their top-level name without considering the configured import environment.

## 17.3 Built-in and frozen modules

Recognize built-in modules such as:

```python
import sys
import math
import time
```

Also support frozen-module classification where available for the selected environment.

## 17.4 Installed third-party distributions

Use package metadata to identify installed distributions and their top-level import packages.

Support:

```python
from PIL import Image
```

where the import name is `PIL` but the distribution name is `Pillow`.

Also handle namespaces that map to multiple distributions.

## 17.5 Distribution mapping

Maintain:

- Import package.
- Distribution name.
- Distribution version where known.
- Installation location.
- Dependency declaration location.
- Optional dependency group where available.

## 17.6 Missing third-party packages

An import that cannot be resolved may be:

- An undeclared first-party module.
- A missing third-party dependency.
- A dynamically provided module.
- A generated module.
- An unresolved import.

Do not automatically classify every unresolved import as a missing PyPI package.

---

# 18. Import Resolution Engine

**Priority: Critical**

The resolver is responsible for determining the most accurate possible target of an import.

## 18.1 Resolution process

Use the following logical process:

```text
Imported Name
      |
      v
Identify Importing Module
      |
      v
Resolve Relative Context
      |
      v
Determine Candidate Names
      |
      v
Consult Project Module Inventory
      |
      v
Resolve Workspace Ownership
      |
      v
Resolve Namespace Portions
      |
      v
Resolve Environment Modules
      |
      v
Resolve External Distribution Metadata
      |
      v
Apply Configured Resolver Extensions
      |
      v
Record Resolution Result
```

This sequence is conceptual. Actual Python import precedence must be respected when constructing the resolution environment.

## 18.2 Python import semantics

Python's import machinery uses several mechanisms:

- `sys.modules`.
- `sys.meta_path`.
- Finders and loaders.
- `sys.path`.
- Package `__path__`.
- Module specifications.
- Namespace package portions.

Buttress must account for these semantics without executing the analysed project.

## 18.3 Avoid executing target modules

Do not use the following as a casual source-discovery mechanism:

```python
import app.database
```

This executes project module code.

It can trigger:

- Database connections.
- Network requests.
- Filesystem changes.
- Environment modification.
- Application initialization.
- Import-time side effects.

Likewise, dotted calls to `importlib.util.find_spec()` require care because finding a submodule can automatically import its parent package.

The resolver should primarily use its statically built source inventory and safe metadata.

## 18.4 Resolution precedence and shadowing

Respect the configured project import environment.

Account for:

- Source-root ordering.
- Workspace roots.
- Environment search paths.
- Built-in modules.
- Frozen modules.
- Standard library.
- Installed packages.
- Configured module overrides.

Do not impose one simplistic rule that every source file is always first-party and always shadows external modules.

Detect shadowing conflicts.

For example, a project-local `json.py` may interfere with what a developer expects to be the standard-library `json` module depending on the active import path.

Report such conflicts.

## 18.5 Resolver extensions

Allow custom resolvers for:

- Generated modules.
- Framework-specific module discovery.
- Custom package loaders.
- Organization-specific namespace mapping.
- External module metadata.

A custom resolver must return structured results with an explicit confidence and provenance.

---

# 19. Import Classification

Each import site must preserve multiple classification attributes.

## 19.1 Core classifications

### Origin

- First-party.
- Workspace.
- External.
- Standard library.
- Built-in.
- Frozen.
- Unresolved.

### Execution context

- Module-level.
- Function-local.
- Class-body.
- Conditional.
- Optional.

### Import timing

- Eager.
- Lazy.
- Unknown.

### Typing context

- Runtime.
- Type-checking.
- Annotation-only where established.
- Mixed.
- Unknown.

### Resolution state

- Resolved.
- Partially resolved.
- Ambiguous.
- Unresolved.

A dynamic import inside a function can simultaneously be:

```text
Origin: First-party
Execution context: Function-local
Timing: Lazy
Typing context: Runtime
Resolution: Resolved
```

Do not force these classifications into one mutually exclusive category.

## 19.2 Classification provenance

For important classifications, record how they were determined.

Examples:

- AST syntax.
- Static constant resolution.
- Import path mapping.
- Distribution metadata.
- Explicit project configuration.
- Custom resolver.
- Grimp backend.
- Manual override.

This will make debugging and future explanation features much easier.

---

# 20. Normalized Import Data Model

All discovered imports must be converted into Buttress-owned models.

The following is the conceptual data structure.

## 20.1 Import site

```python
@dataclass(frozen=True)
class ImportSite:

    import_id: str

    importer: ModuleId

    source_location: SourceLocation

    original_statement: str

    import_kind: ImportKind

    base_module: str | None

    imported_names: tuple[ImportedName, ...]

    resolved_targets: tuple[ModuleId, ...]

    execution_context: ExecutionContext

    classifications: ImportClassifications

    resolution: ResolutionResult

    conditional_expression: str | None
```

The final implementation may use different class and field names.

The information represented by the model must remain available.

## 20.2 Imported name

```python
@dataclass(frozen=True)
class ImportedName:

    name: str

    alias: str | None

    symbol_kind: str

    resolved_target: ModuleId | None

    confidence: str
```

`symbol_kind` should distinguish known modules, known symbols, possible submodules and unresolved attributes.

## 20.3 Source location

```python
@dataclass(frozen=True)
class SourceLocation:

    path: str

    line_start: int

    line_end: int

    column_start: int | None

    column_end: int | None
```

Paths must have a normalized repository-relative representation for reporting.

The original absolute path may be retained internally where required.

## 20.4 Resolution result

A resolution result must include:

- Status.
- Candidate modules.
- Selected module where unambiguous.
- Source origin.
- Resolver provenance.
- Confidence.
- Ambiguity reason.
- Missing-target reason.

Never store an arbitrary selected target if multiple incompatible targets remain possible.

---

# 21. Dependency Graph Integration

The normalized import records must be consumed by the graph builder.

## 21.1 Module-level relationships

Example:

```python
from app.database import connection
```

The graph records the dependency from the importing module to the resolved target module or package.

The imported symbol remains separately recorded.

## 21.2 Multiple import sites

Example:

```python
import app.database
from app.database import connection
```

These are two import sites but may represent one aggregated module-to-module dependency relationship.

The graph should retain both source locations.

## 21.3 Runtime graph

Contains relationships considered relevant to runtime module dependencies.

## 21.4 Typing graph

Contains relationships needed for static typing.

## 21.5 Combined graph

May expose both dependency types through explicit filters.

The combined graph must preserve the classification of each edge.

## 21.6 Lazy graph view

Lazy imports must be available as a separately filterable relationship category.

They are still architectural dependencies.

---

# 22. Partial and Incomplete Analysis

**Priority: Critical**

This is a non-negotiable reliability requirement.

The scanner must never interpret an analysis failure as evidence that no dependency exists.

## 22.1 Parse failures

If a Python file cannot be parsed:

- Record the file.
- Record the parsing error.
- Preserve available file metadata.
- Mark outgoing dependency analysis as incomplete.
- Do not silently omit the file.

## 22.2 Unresolved imports

Record:

- Import location.
- Imported name.
- Candidate targets.
- Resolution status.
- Reason for failure.

## 22.3 Ambiguous imports

If multiple source locations or module targets could satisfy an import, preserve every candidate and report ambiguity.

## 22.4 Completeness states

Each scanned module should have a completeness state.

Possible states:

- `complete`
- `partial`
- `failed`
- `excluded`

An excluded module is different from a failed module.

## 22.5 Project completeness

Calculate an aggregate analysis-completeness status.

Possible states:

- `complete`
- `partially_complete`
- `failed`

## 22.6 Contract implications

Contracts must know which parts of the graph are incomplete.

For example, if a database module could not be parsed, Buttress cannot honestly guarantee that it has no forbidden API dependencies.

The result must indicate uncertainty or fail under strict analysis policy.

A partial graph must never be reported as a fully validated architecture.

---

# 23. Import Analysis of External Packages

By default, external packages should be represented as imported external dependency nodes.

The scanner must not recursively analyse every installed distribution automatically.

That could create extremely large graphs unrelated to the user's internal architecture.

Support optional external-source inspection where explicitly configured and technically feasible.

Potential scope:

- Installed Python source packages.
- Stub packages.
- Selected vendor packages.
- Explicitly included third-party packages.

External package relationships must be marked separately from first-party relationships.

Buttress must distinguish:

- The dependency an application has on an external package.
- The dependencies that package itself has on other modules.

These are different graph relationships.

---

# 24. Package Metadata and Dependency Mapping

Use distribution metadata to improve external classification.

Support:

- Distribution names.
- Import package names.
- Installed versions.
- Installation locations.
- Namespace package portions.
- Optional dependency groups.
- Development dependencies where relevant.

Recognize mappings such as:

```text
Import: PIL
Distribution: Pillow
```

```text
Import: yaml
Distribution: PyYAML
```

```text
Import: cv2
Distribution: opencv-python
```

```text
Import: sklearn
Distribution: scikit-learn
```

Do not assume a one-to-one relationship between import packages and distributions.

One distribution may provide multiple import packages, and one namespace may contain modules from multiple distributions.

Package metadata must be treated as supporting evidence, not the sole source of truth for namespace ownership.

---

# 25. Standard Library Identification

Standard-library classification must be Python-version-aware.

Requirements:

- Identify built-in modules.
- Identify frozen modules where possible.
- Identify standard-library modules.
- Account for platform-specific modules.
- Account for target Python version.
- Detect project modules shadowing standard-library names.
- Distinguish external packages with similar names.

If the selected target interpreter differs from the scanning interpreter, use version-appropriate metadata or report classification uncertainty.

Never assume the standard library inventory of the current interpreter automatically represents a different Python target version.

---

# 26. Dynamic Module and Import Hooks

Python permits custom import finders and loaders.

Static filesystem discovery cannot reliably reproduce every arbitrary runtime import mechanism.

Buttress must acknowledge this limitation.

## 26.1 Recognized mechanisms

Support common import mechanisms through static analysis and configured resolvers.

## 26.2 Custom loaders

Do not execute custom loaders to discover their behaviour.

Allow explicit custom resolver plugins.

## 26.3 Framework-generated modules

Support configurable integrations or mapping rules for projects that generate modules at runtime.

Examples may include:

- Plugin systems.
- Framework registries.
- Generated clients.
- ORM-generated modules.

## 26.4 Uncertainty

A module generated dynamically must be classified as unknown or externally supplied unless sufficient metadata is available.

Do not invent a source path or pretend it was parsed.

---

# 27. Performance and Large-Codebase Requirements

**Priority: Critical**

Import discovery must be designed for large repositories from the first implementation.

## 27.1 Avoid repeated parsing

- Hash or fingerprint source content.
- Reuse valid source-analysis cache entries.
- Avoid parsing unchanged files unnecessarily.
- Reuse metadata from earlier analysis where safe.

## 27.2 Parallel analysis

Parallelize source parsing where practical.

Avoid:

- Creating excessive processes.
- Repeatedly serializing large syntax trees.
- Duplicating parser caches.
- Running multiple uncontrolled parallelism layers.

## 27.3 Efficient source inventory

Avoid repeated recursive directory traversal.

Maintain normalized source-root and file indexes.

## 27.4 Efficient resolution

Use indexed module names and source locations.

Avoid repeatedly searching the entire filesystem for every import.

## 27.5 Incremental discovery

When source files change:

1. Identify affected files.
2. Reparse changed content.
3. Remove deleted modules.
4. Recalculate affected relative imports.
5. Update relevant module resolution.
6. Invalidate affected graph relationships.
7. Produce an updated graph snapshot.
8. Compare results against a clean full scan in tests.

## 27.6 Memory management

Do not retain unnecessary full source text or syntax trees after normalized import metadata has been created.

Retain source content only where needed for:

- Cached parsing.
- Accurate diagnostics.
- Explicitly requested source inspection.

Measure memory usage on realistic large repositories.

## 27.7 Performance instrumentation

Collect:

- Files discovered.
- Files parsed.
- Files skipped.
- Cache hits.
- Cache misses.
- Imports extracted.
- Imports resolved.
- Imports unresolved.
- Ambiguous imports.
- Namespace portions.
- Parse failures.
- Resolution time.
- Graph construction time.
- Peak memory where measurable.

---

# 28. Caching and Incremental Source Analysis

Cache normalized file-analysis results independently from final contract results.

## 28.1 Source cache contents

Store:

- File fingerprint.
- Parser version.
- Target Python version.
- Normalized imports.
- Source metadata.
- Export information.
- Conditional context.
- Dynamic import records.
- Analysis completeness.
- Relevant configuration fingerprint.

## 28.2 Invalidation

Invalidate relevant cached data when:

- Source content changes.
- A source file is renamed.
- A source file is deleted.
- Source roots change.
- Workspace configuration changes.
- Python target version changes.
- Import-analysis settings change.
- Resolver configuration changes.
- Parser/backend version changes.

## 28.3 Consistency

Incremental analysis must produce equivalent normalized imports and graph relationships to a fresh full analysis.

If this cannot be guaranteed, perform a full reanalysis.

---

# 29. Security Requirements

Import discovery must analyse arbitrary user repositories safely.

Mandatory rules:

1. Never execute source modules during normal scanning.
2. Never invoke arbitrary project functions to resolve an import.
3. Never import project packages merely to inspect their metadata.
4. Never execute project configuration code.
5. Avoid arbitrary plugin loading.
6. Validate symbolic-link handling.
7. Prevent path traversal.
8. Avoid unsafe cache deserialization.
9. Handle malformed source files safely.
10. Keep analysis local by default.

An import statement is source code to analyse, not an instruction for Buttress to execute.

---

# 30. Import Discovery CLI Integration

Expose useful diagnostics through the CLI.

## Full scan

```bash
buttress scan --full
```

## Scan a workspace

```bash
buttress scan --workspace payments
```

## Inspect unresolved imports

```bash
buttress scan --show-unresolved
```

## Explain an import

```bash
buttress explain app.api app.database
```

## Display source inventory

```bash
buttress scan --show-modules
```

## Include typing dependencies

```bash
buttress scan --include-type-only
```

## Display resolution diagnostics

```bash
buttress scan --verbose --debug
```

The CLI must not expose parser-specific implementation objects.

It should present normalized analysis information.

---

# 31. Import Discovery API

Expose stable programmatic analysis functionality.

Conceptual usage:

```python
from buttress.api import analyze_project

analysis = analyze_project(".")

for module in analysis.modules:

    print(module.name)

    for dependency in analysis.graph.direct_dependencies(
        module.id
    ):
        print(dependency)
```

Allow access to:

- Module inventory.
- Import sites.
- Resolved dependencies.
- Unresolved imports.
- Ambiguity records.
- Type-only dependencies.
- Lazy dependencies.
- External dependencies.
- Analysis completeness.
- Source locations.

The API must expose Buttress-owned models.

It must not expose raw Grimp or LibCST objects as permanent public interfaces.

---

# 32. Testing Requirements

Import discovery must have a particularly comprehensive test suite.

## 32.1 Module identification

Test:

- Regular packages.
- Namespace packages.
- Nested packages.
- Flat layouts.
- `src/` layouts.
- Multiple source roots.
- Monorepositories.
- File-module collisions.
- Package initializers.
- Scripts.
- Symlinks.

## 32.2 Import statements

Test:

- Standard imports.
- Relative imports.
- Aliased imports.
- From imports.
- Multiple imported symbols.
- Star imports.
- Function-local imports.
- Class-body imports.
- Conditional imports.
- Optional imports.
- Dynamic imports.
- Lazy imports.

## 32.3 Type-checking

Test:

- Direct `TYPE_CHECKING`.
- Qualified `typing.TYPE_CHECKING`.
- Aliased imports.
- `typing_extensions`.
- Shadowed constants.
- Else branches.
- Nested conditions.
- Type-only symbols.
- Type annotations.
- `.pyi` companion files.
- Stub-only packages.

## 32.4 Resolution

Test:

- First-party imports.
- Workspace imports.
- Standard library.
- External packages.
- Namespace portions.
- Relative imports.
- Re-exports.
- Ambiguous names.
- Missing modules.
- Distribution-name mappings.
- Project shadowing.

## 32.5 Incomplete analysis

Test:

- Syntax errors.
- Unreadable files.
- Unresolved imports.
- Ambiguous imports.
- Unsupported dynamic imports.
- Missing source roots.
- Invalid workspace declarations.

Verify that none of these failures is silently treated as a clean import graph.

## 32.6 Large-repository tests

Use real multi-package source fixtures and generated projects at different scales.

Measure:

- Parsing speed.
- Resolution speed.
- Memory usage.
- Cache effectiveness.
- Incremental analysis.
- Namespace-resolution cost.

## 32.7 Differential testing

Compare applicable graph relationships against Grimp for shared supported import scenarios.

Use Import Linter as an additional reference for contract-level outcomes.

The objective is to detect implementation differences, not to blindly reproduce backend limitations.

---

# 33. Known Limitations and Explicit Uncertainty

Static analysis cannot always determine every runtime dependency.

The following cases must be documented.

## Dynamically constructed imports

```python
importlib.import_module(get_module_name())
```

The target may not be statically resolvable.

## Runtime-generated modules

A framework may generate importable modules dynamically.

Their actual source location may not exist in the repository.

## Custom import hooks

A project may completely customize Python's import system.

Static filesystem analysis cannot guarantee equivalence with arbitrary runtime import behaviour.

## Dynamic package exports

`__getattr__` and dynamically constructed `__all__` can expose symbols that static inspection cannot fully enumerate.

## Conditional execution

Environment-dependent branches may differ between development, testing and production.

The scanner must preserve uncertainty rather than choosing one environment arbitrarily.

## Plugin loading

A plugin registry may refer to external code through metadata or runtime discovery.

This is not necessarily a conventional static import relationship.

These cases must be represented in the analysis model so that contracts and strictness policies can account for them.

---

# 34. Definition of Done

The import discovery engine is complete only when:

### Source discovery

- Regular packages work.
- Namespace packages work.
- Multiple source roots work.
- Workspaces work.
- Monorepositories work.
- Duplicate module identities are detected.
- Source exclusions are reliable.

### Parsing

- Supported Python import syntax is discovered.
- Import statements preserve original information.
- Source locations are accurate.
- Relative imports are resolved correctly.
- Dynamic imports are classified.
- Type-checking imports are distinguished.
- Lazy imports are supported.
- Stub files are analysed.

### Resolution

- First-party modules are correctly resolved.
- External packages are classified.
- Namespace portions are handled correctly.
- Standard-library identification is version-aware.
- Import aliases are preserved.
- Re-exports are handled.
- Ambiguous imports remain explicit.
- Missing modules are not silently ignored.

### Performance

- Source-analysis caching works.
- Incremental scanning works.
- Full and incremental results are equivalent.
- Large repositories have benchmarks.
- Memory consumption is measured.
- Parallel analysis is controlled.

### Reliability

- No target source is executed.
- Unresolved imports remain visible.
- Partial analysis is identified.
- Contract consumers receive accurate metadata.
- Graph results are deterministic.
- All critical behaviours have regression tests.

---

# 35. Final Import Discovery Principle

Import discovery must be the most reliable part of Buttress.

Every subsequent feature relies on the quality of the module identities, import records and dependency relationships produced by this component.

A wrong import relationship can create a false architectural violation or allow a real violation to go undetected.

The engine must therefore preserve actual source information, understand Python import semantics, distinguish runtime from typing dependencies and represent uncertainty honestly.

**Buttress must analyse what Python code actually imports, not merely what its filenames or configuration appear to suggest.**