# 03 — CRC Cards: Non-Linear Story & Scene Graph Editor

## Overview
This document defines the Class-Responsibility-Collaborator (CRC) cards for **Option A (Non-Linear Story & Scene Graph Editor)**. Classes are grouped into **Information Holders** (domain state, structure, and invariants) and **Service / Persistence / Generator Classes** (storage, LLM strategies, and orchestration).

---

## Part 1: Information Holders

### 1. `Story` (Composite Root)
* **Responsibilities:**
  * Act as the root aggregate for a non-linear story project.
  * Hold the ordered list of `Chapter` instances and global registries of `CharacterCard`, `LocationCard`, `SceneCard`, and custom topic/background cards (`TopicCard`).
  * Support creating, renaming, reordering/swapping, and deleting `Chapter` instances (`delete_chapter()`, blocking deletion if any scene inside the chapter is `LOCKED`).
  * Support creating, updating/editing, and reordering cards while preserving content.
  * Coordinate safe deletion or reference unlinking of `CharacterCard`, `LocationCard`, and `TopicCard` across scenes (respecting `LOCKED` scene guards) and updating `linked_locations` on affected characters when a location is deleted.
* **Collaborators:** `Chapter`, `CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`

### 2. `Chapter`
* **Responsibilities:**
  * Maintain a validated, non-empty `title` (supporting creation and renaming).
  * Maintain an ordered sequence of `SceneCard` references (supporting non-linear drafting and reordering/swapping).
  * Compute the chapter-level emotional arc/sequence across its scenes (`emotional_valence` from `-1.0` to `+1.0`).
* **Collaborators:** `SceneCard`

### 3. `StoryCard` (Abstract Base Class)
* **Responsibilities:**
  * Define common identity, title/name, notes/metadata, and serialization hooks shared across cards.
* **Collaborators:** `CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`

### 4. `CharacterCard` (extends `StoryCard`)
* **Responsibilities:**
  * Store character attributes: `name`, `role` (`Protagonist`, `Antagonist`, `Supporting`, `Minor`), `background`, `personality`, and associated location reference(s) (`linked_locations` / `location_ids`).
  * Validate required fields (such as non-empty name).
* **Collaborators:** `StoryCard`, `LocationCard`, `SceneCard`

### 5. `LocationCard` (extends `StoryCard`)
* **Responsibilities:**
  * Store location attributes: `name`, `setting_type` (`Exterior`, `Interior`, `Transition`, `Other`), `atmosphere`, `sensory_details`, and story/world context notes.
  * Validate required fields (such as non-empty name).
* **Collaborators:** `StoryCard`, `CharacterCard`, `SceneCard`

### 6. `SceneCard` (extends `StoryCard`)
* **Responsibilities:**
  * Represent a scene (focused on a protagonist interaction) with `title`, `mood` (e.g., *angry*), `emotional_valence` (`float` in `[-1.0, +1.0]`), `summary`, `prose_text`, `character_ids`, `location_id` (or linked location IDs), and lifecycle `status`.
  * Enforce the scene lifecycle state machine (`OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`) and guard conditions (such as preventing LLM prose overwrite when `LOCKED`).
* **Collaborators:** `StoryCard`, `CharacterCard`, `LocationCard`

### 7. `TopicCard` (Blank / Renamable Card, extends `StoryCard`)
* **Responsibilities:**
  * Start blank/minimal so writers can rename it (e.g., *History*, *Language*, *Geography*, story background, or character background) and record world-building notes.
* **Collaborators:** `StoryCard`, `Story`

---

## Part 2: Service, Repository & Generator Classes

### 8. `StoryRepository`
* **Responsibilities:**
  * Serialize and deserialize `Story`, `Chapter` ordering/manifest, and all cards (`CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`) into human-readable Markdown (`.md`) files with YAML frontmatter via `PyYAML`.
  * Immediately persist card edits, deletions, and chapter/scene reordering without losing card content or prose.
* **Collaborators:** `Story`, `Chapter`, `StoryCard`, `CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`

### 9. `PassageGenerator` (Strategy Interface)
* **Responsibilities:**
  * Define a common contract to assemble prompt context from an active `SceneCard` and its linked cards (`CharacterCard`, `LocationCard`, and relevant background/topic context) and generate draft prose.
* **Collaborators:** `SceneCard`, `CharacterCard`, `LocationCard`, `TopicCard`

### 10. `OllamaGenerator` / `OpenAIGenerator` / `MockPassageGenerator` (Implement `PassageGenerator`)
* **Responsibilities:**
  * `OllamaGenerator`: invoke a local Ollama endpoint to draft scene prose from assembled context.
  * `OpenAIGenerator`: invoke an OpenAI-compatible cloud/local API endpoint to draft scene prose from assembled context.
  * `MockPassageGenerator`: provide deterministic offline prose generation for unit tests (`pytest`) without external API keys or a live server.
* **Collaborators:** `PassageGenerator`, `SceneCard`, `CharacterCard`, `LocationCard`

### 11. `StoryService` (Application / Orchestration Facade)
* **Responsibilities:**
  * Coordinate use-case workflows between domain entities, `StoryRepository`, and `PassageGenerator` (working alongside the NiceGUI UI in `src/ui/app.py`, which handles dialog orchestration, empty-story startup state, and persistence triggers).
  * Surface domain exceptions cleanly to callers.
* **Collaborators:** `Story`, `Chapter`, `SceneCard`, `StoryRepository`, `PassageGenerator`
