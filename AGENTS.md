# AGENTS.md — Capstone Contract (Option A: Non-Linear Story & Scene Graph Editor)

## 1. Runtime & Stack Rules
* **Language Version:** Python 3.11+ with explicit type annotations.
* **Persistence Format:** Human-readable plain-text Markdown (`.md`) files with YAML frontmatter parsed and serialized using `PyYAML` (`pyyaml`). Never rely on fragile regex parsing for frontmatter or structured metadata.
* **Testing Framework:** `pytest`. Domain and persistence tests must run completely offline using `tmp_path` and `MockPassageGenerator` (no live Ollama server, external network call, or API key required during test runs).
* **UI Framework:** `NiceGUI` in `src/ui/app.py`.

## 2. Architecture & Domain Boundaries
* **Strict Layering:**
  * `src/domain/`: Pure domain entities, composite hierarchy (`Story` → `Chapter` → `SceneCard`), card types (`StoryCard`, `CharacterCard`, `LocationCard`, `SceneCard`, and blank/renamable topic cards), state machine transitions and guard conditions, `StoryRepository`, `PassageGenerator` strategies, and service/orchestration helpers.
  * `src/ui/app.py`: Delegated NiceGUI interface only. **Zero business logic** in UI event handlers or callbacks; delegate all operations to domain/service classes and catch domain exceptions cleanly for user feedback.
* **Scope Discipline:** Keep the core domain focused (5–7 primary domain classes), matching `04_class_diagram.puml` and `05_state_diagram.puml`. Do not invent unmodeled domain classes without updating the UML design artifacts first.

## 3. State Machine & Invariants
* **Scene Lifecycle:** `OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`.
* **Lock Guard:** Attempting to overwrite prose on a `LOCKED` scene via LLM generation must raise a domain exception (`SceneLockedError`) and leave existing prose intact.
* **Card Deletion / Unlinking:** Deleting a `CharacterCard` or `LocationCard` must either be blocked when referenced by a `LOCKED` scene or cleanly unlink references across scenes according to the agreed domain rule.
* **Ordering & Manifest Integrity:** Reordering or swapping chapters and scenes must immediately update the persisted order without losing card content or scene prose.

## 4. Workflow & Git Milestones
* Respect the milestone sequence (`M1` → `m2-design-freeze` → `m3-domain-verified` → `m4-final-submission`).
* Any modification to `design/` after `m2-design-freeze` must be explicit and justified in the final architectural reflection report.
