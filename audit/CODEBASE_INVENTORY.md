# Production Codebase Inventory (`src/buttress/`)

Verified directly against the repository tree (`Get-ChildItem -Recurse src/buttress -Filter *.py` and `*.js`):
**136 Python files** and **23 JavaScript files** (plus HTML/CSS static assets).

| Package / Directory | Python Files | JS Files | Audit Coverage |
| --- | --- | --- | --- |
| `src/buttress/` (root) | 3 | 0 | Inspected by subsystem review |
| `src/buttress/analysis/` | 9 | 0 | Inspected by Analysis/Config/Contracts/Domain audit |
| `src/buttress/api/` | 6 | 0 | Inspected by CLI/API/Plugins/VCS audit |
| `src/buttress/application/` | 9 | 0 | Inspected by CLI/API/Plugins/VCS audit |
| `src/buttress/cli/` | 27 | 0 | Inspected by CLI/API/Plugins/VCS audit |
| `src/buttress/configuration/` | 10 | 0 | Inspected by Analysis/Config/Contracts/Domain audit |
| `src/buttress/contracts/` | 12 | 0 | Inspected by Analysis/Config/Contracts/Domain audit |
| `src/buttress/domain/` | 10 | 0 | Inspected by Analysis/Config/Contracts/Domain audit |
| `src/buttress/infrastructure/` | 11 | 0 | Inspected by CLI/API/Plugins/VCS + Cache reviews |
| `src/buttress/integrations/` | 4 | 0 | Inspected by CLI/API/Plugins/VCS audit |
| `src/buttress/plugins/` | 3 | 0 | Inspected by CLI/API/Plugins/VCS audit |
| `src/buttress/remediation/` | 18 | 0 | Inspected by Server/UI/Remediation/Utils audit |
| `src/buttress/server/` | 7 | 23 | Inspected by Server/UI/Remediation/Utils audit |
| `src/buttress/utils/` | 3 | 0 | Inspected by Server/UI/Remediation/Utils audit |
| **Total** | **136** | **23** | **136 Python + 23 JS files in scope** |
