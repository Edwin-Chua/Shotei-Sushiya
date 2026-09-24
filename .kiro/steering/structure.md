---
inclusion: always
---

<!--
  MIRROR: this file is kept in sync with `.agents/rules/structure.md`
  (used by other agent tooling). Edit both when the rules change.
-->

# Project Structure Guidelines & Source of Truth

## 1. Architecture Source of Truth (`docs/project_structure.md`)
- **Strict Adherence**: Always read and adhere to `docs/project_structure.md` before planning, designing, modifying, or refactoring any code:
  - Refer to it directly for engine architecture (`core/`), reusable UI (`ui/`), scene allocations (Members 1–4), shared state schemas (`GameState` & `Inventory`), universal controls, and the fixed 1920x1080 virtual canvas.
- **No Duplication or State Isolation**: Do not duplicate core engine mechanics in scene files, and do not bypass the shared `GameState` with isolated mocks or ad-hoc variables.

## 2. Living Documentation Maintenance
- **Keep `docs/project_structure.md` in Sync**: Whenever you propose or implement structural modifications (e.g., adding or refactoring shared `core/` or `ui/` modules, extending `GameState` / `Inventory` fields, adding developer tools, or adjusting scene contracts), **update `docs/project_structure.md`** immediately to reflect the new architecture.
