# Architectural Reflection Report (2 Pages)

**Project:** Non-Linear Story & Scene Graph Editor (Option A)  
**Course / Stack:** OOAD Capstone · Python 3.11+, `PyYAML`, `pytest`, `NiceGUI`, OpenCode  
**Milestones:** `M1` → `m2-design-freeze` → `m3-domain-verified` → `m4-final-submission`

---

## Problem Framing, Layered Design & UML Evolution

### 1. Why We Built the Architecture This Way
When we started this capstone, the biggest temptation was to jump straight into building a nice-looking UI and wiring an LLM call directly to a button click. Because our target app is a **Non-Linear Story & Scene Graph Editor**, writers do not work sequentially from Chapter 1 to the ending: they jot down blank topic cards (renaming them later to *History*, *Character Background*, etc.), link characters and locations, track a scene's `mood` and `emotional_valence` (`-1.0` to `+1.0`), and reorder scenes freely. If we had mixed UI state, file I/O, and LLM calls inside the same handlers, small edits would have broken saved stories or silently overwritten finished prose.

To keep the project manageable and defensible during our demo, we split the system into three layers:
* **Domain Layer (`src/domain/models.py`, `service.py`):** Holds the composite hierarchy (`Story` → `Chapter` → `SceneCard`), card types (`CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`), lifecycle states (`OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`), valence checks, and guard exceptions (`SceneLockedError`, `CardInUseError`, `DomainValidationError`).
* **Persistence Layer (`src/domain/repository.py`):** Uses `PyYAML` to read and write human-readable Markdown files with YAML frontmatter so story cards and chapter manifests stay inspectable in Git.
* **Generation & UI Layers (`src/domain/generators.py`, `src/ui/app.py`):** Wraps `MockPassageGenerator`, `OllamaGenerator`, and `OpenAIGenerator` behind `PassageGenerator`, while keeping `NiceGUI` callbacks free of business logic.

### 2. What Changed During `PLAN` Audits & UML Evolution
Keeping both `.puml` files and Mermaid `.md` files helped us view diagrams directly on GitHub while preserving formal UML naming, though it also created extra drift risks. Running read-only `PLAN` audits in OpenCode before `m2-design-freeze` caught a few concrete issues before we wrote production code:
* **Mermaid & Diagram Cleanup:** We caught a stray `end` keyword in one of the sequence diagrams that broke GitHub rendering, and we aligned method names across the class and sequence diagrams so `StoryService` matched the domain guards.
* **Where Guards Actually Belong:** Early on, it was unclear whether preventing AI overwrites on a `LOCKED` scene belonged in the UI drawer or the generator. Moving the `LOCKED` check into `SceneCard.mark_drafted()`—and re-checking it in `StoryService.draft_scene_prose()`—meant even direct calls or future UI changes could not silently clobber locked prose.
* **Deleting Referenced Cards:** We also had to decide between silently unlinking cards and blocking deletion. Raising `CardInUseError` when a `LOCKED` scene references a card (unless `force_unlink` is explicitly requested) made our safety rule testable instead of implicit.

---

## Verification, Trade-Offs & Lessons Learned

### 3. Testing Offline & Catching Regressions
One of the most practical decisions we made was keeping `pytest` 100% offline with `tmp_path` and `MockPassageGenerator`. Waiting on a live Ollama server or an API key during every edit would have slowed down iteration and made CI/grading flaky. Our `TC-01`–`TC-10` suite covered both happy paths (renamable blank topic cards, emotional arcs, non-linear reordering, YAML frontmatter round-trips) and negative guard tests (out-of-range valence values, attempting to overwrite a `LOCKED` scene, deleting a card tied to a locked scene, and generator failures leaving existing prose untouched).

### 4. Trade-Offs We Accepted
* **Markdown + YAML Frontmatter vs. SQLite/JSON:** Saving one `.md` file per card plus `story.md` is slightly more verbose on disk than a single database, but diffs are easy to read and manual recovery is straightforward.
* **Dual UML Formats (`.puml` + `.md`):** Maintaining two representations added minor editing overhead in Phase 2, which we accepted to satisfy formal deliverables without sacrificing GitHub previews.
* **Synchronous UI Refresh in NiceGUI:** Calling `render_all.refresh()` after mutations works cleanly for a single-user capstone demo, though larger stories would benefit from targeted component updates and async background tasks for slow remote LLM calls.

### 5. Working With OpenCode & What We Learned
Using `AGENTS.md` as a contract—combined with `PLAN` audits, milestone tags, and `/undo` whenever OpenCode drifted into unmodeled helper classes—kept our final submission much closer to our UML design than ad-hoc prompting would have. If we were to start over, we would write the negative guard assertions even earlier: diagrams explain what we *intended* to build, while failing-without-the-guard tests prove the architecture actually holds.
