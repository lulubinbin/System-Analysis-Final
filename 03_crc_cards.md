# 03 — CRC Cards: Non-Linear Story & Scene Graph Editor

## Overview
This document defines the Class-Responsibility-Collaborator (CRC) cards for **Option A (Non-Linear Story & Scene Graph Editor)**. Classes are grouped into **Information Holders** (domain state, structure, and invariants) and **Service / Persistence / Generator Classes** (storage, LLM strategies, and orchestration).

---

## Part 1: Information Holders

### 1. `Story` (Composite Root)
* **Responsibilities:**
  * Act as the root aggregate for a non-linear story project.
  * Hold the ordered list of `Chapter` instances and global registries of `CharacterCard`, `LocationCard`, `SceneCard`, and custom topic/background cards.
  * Support reordering/swapping chapters and scenes while preserving card content.
  * Coordinate safe card deletion or reference unlinking across scenes (respecting `LOCKED` scene guards).
* **Collaborators:** `Chapter`, `CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`

### 2. `Chapter`
* **Responsibilities:**
  * Maintain an ordered sequence of `SceneCard` references (supporting non-linear drafting and reordering/swapping).
  * Compute the chapter-level emotional arc/sequence across its scenes (`emotional_valence` from `-1.0` to `+1.0`).
* **Collaborators:** `SceneCard`

### 3. `StoryCard` (Abstract Base Class)
* **Responsibilities:**
  * Define common identity, title/name, notes/metadata, and serialization hooks shared across cards.
* **Collaborators:** `CharacterCard`, `LocationCard`, `SceneCard`, `TopicCard`

### 4. `CharacterCard` (extends `StoryCard`)
* **Responsibilities:**
  * Store character attributes: `name`, `background`, `personality`, `goals`, and associated location reference(s) (`location_ids` / primary location).
  * Validate required fields (such as non-empty name).
* **Collaborators:** `StoryCard`, `LocationCard`, `SceneCard`

### 5. `LocationCard` (extends `StoryCard`)
* **Responsibilities:**
  * Store location attributes: `name`, `atmosphere`, `sensory_details`, and story/world context notes.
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
  * Immediately persist chapter/scene reordering without losing card content or prose.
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

### 11. `StoryService` (Application / Orchestration Facade for UI)
* **Responsibilities:**
  * Coordinate use-case workflows between domain entities, `StoryRepository`, and `PassageGenerator` so the NiceGUI interface (`src/ui/app.py`) contains zero business logic.
  * Surface domain exceptions cleanly to callers.
* **Collaborators:** `Story`, `Chapter`, `SceneCard`, `StoryRepository`, `PassageGenerator`
