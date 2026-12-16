# 01 — Problem Brief: Non-Linear Story & Scene Graph Editor

## 1. Stakeholder Context & Vision
Creative writers and narrative designers draft non-linear stories idea by idea—without starting from the beginning or following a rigid linear sequence—using index cards for characters, locations, scenes, and world-building topics. Starting from blank or minimal cards, authors can rename custom topic cards (such as *History*, *Language*, or *Geography*), record story and character background details, associate characters with locations, and model each scene as an interaction involving the protagonist.

Authors can freely reorder or swap scenes and chapters, track emotional ups and downs across a chapter or full story (for example, spotting a high-intensity *angry* scene via mood and emotional valence), and invoke a local (Ollama) or cloud (OpenAI-compatible) LLM to draft prose grounded in the active scene's linked cards—all persisted as human-readable plain-text Markdown files.

## 2. Core Scope & Entities
* **Story (Composite Root):** Holds the ordered list of chapters as well as global registries of character cards, location cards, and custom topic/background cards.
* **Chapter:** Represents an ordered sequence of scene references and computes the emotional arc across its scenes.
* **StoryCard Hierarchy:**
  * Abstract base class (`StoryCard`)
  * `CharacterCard`: captures name, background info, personality, goals, and location association(s)
  * `LocationCard`: captures name, atmosphere, and sensory details
  * `SceneCard`: captures title, protagonist interaction focus, `mood` (e.g., *angry*), `emotional_valence` (`-1.0` to `+1.0`), summary, prose text, linked character IDs, and location reference(s)
  * **Blank / Renamable Topic Cards:** initialized blank/minimal at the start so writers can rename them and use them for story background or world-building categories
* **StoryRepository:** Serializes and deserializes cards, background/topic entries, and chapter/scene ordering into Markdown files with YAML frontmatter on disk.
* **PassageGenerator (Strategy Interface):** Implemented by `OllamaGenerator` and `OpenAIGenerator` (plus offline test/mock implementations) to build prompt context from the active scene and its linked cards to draft prose.

## 3. Domain Invariants & State Rules
* **SceneCard Lifecycle:** Transitions through `OUTLINED` → `DRAFTED` (once prose is written or LLM-generated) → `REVISED` → `LOCKED`.
* **Lock Guard:** Overwriting prose on a `LOCKED` scene via LLM generation must be prevented.
* **Card Deletion / Unlinking:** Deleting a `CharacterCard` or `LocationCard` must either be blocked when referenced by a `LOCKED` scene or cleanly unlink references across scenes.
* **Ordering & Persistence:** Reordering or swapping chapters and scenes must immediately update the persisted manifest/ordering without losing card content or prose.

## 4. Persistence & Interface Boundaries
* **Storage Format:** Plain-text Markdown (`.md`) files with YAML frontmatter parsed and written via Python's `PyYAML` library (avoiding fragile regex parsing).
* **Delegated UI (NiceGUI):** Provides card library tabs, chapter/scene outline and reordering controls, an emotional cycle chart (`ui.matplotlib` or `ui.plotly`) over `emotional_valence`, and an "AI Passage Assistant" drawer, while delegating business logic to the domain/service layer.

## 5. Open Questions for Stakeholder Confirmation
* Can a `SceneCard` link to multiple characters and multiple locations, or a single primary location?
* When a `CharacterCard` or `LocationCard` is linked to a `LOCKED` scene, should deletion strictly raise an error or unlink non-locked scenes while protecting locked ones?
* Should LLM prose generation overwrite `prose_text` directly or return a draft candidate for user review before updating the scene?
* What exact structure should blank topic cards have (title, body notes, and optional tags/category)?[cite: 1]
