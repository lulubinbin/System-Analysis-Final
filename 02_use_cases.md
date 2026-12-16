# 02 — Use Cases: Non-Linear Story & Scene Graph Editor

## Overview
This document defines six core use cases for the **Non-Linear Story & Scene Graph Editor** (`Option A`), covering blank/renamable topic and background cards, character-location classification, protagonist-centered scenes with emotional valence, non-linear scene reordering, LLM prose generation with state guards, and card deletion/unlinking rules.

---

## UC-01: Create and Rename Story, Character, Location, and Blank Topic Cards
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A `Story` project is open; `StoryRepository` is initialized.
* **Main Flow:**
  1. The user selects a card type (`CharacterCard`, `LocationCard`, `SceneCard`, or a blank/custom topic card).
  2. For a blank topic card, the user starts from an empty/minimal card and renames it (e.g., *History*, *Language*, *Geography*, or story/character background).
  3. The user fills in card attributes (such as character background, personality, goals, and associated location(s); location atmosphere and sensory details; or topic notes).
  4. The domain assigns a unique ID and registers the card in the `Story`.
  5. `StoryRepository` persists the card as a Markdown file with YAML frontmatter.
* **Exception / Alternative Flows:**
  * **E1 — Blank or Duplicate Name on Required Cards:** If a required name (such as a character or location name) is missing or invalid, the domain rejects creation with a validation error and does not write a partial file.
  * **E2 — Disk Write Failure:** If `StoryRepository` encounters an I/O error while saving the `.md` file, it raises a persistence error without corrupting existing in-memory state.

---

## UC-02: Author a Protagonist Scene with Mood and Emotional Valence
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A `Story` and at least one `Chapter` exist; character and location cards are available.
* **Main Flow:**
  1. The user creates a `SceneCard` representing a protagonist interaction, specifying its title, summary, `mood` (e.g., *angry*, *tense*, *hopeful*), and `emotional_valence` (`-1.0` to `+1.0`).
  2. The user links relevant character IDs (including the protagonist and characters associated with the scene's location) and location reference(s) to the scene.
  3. The scene starts in the `OUTLINED` state and is attached to a `Chapter`.
  4. `StoryRepository` persists the scene card and updated chapter manifest.
* **Exception / Alternative Flows:**
  * **E1 — Out-of-Range Emotional Valence:** If `emotional_valence` is outside `[-1.0, +1.0]`, the domain rejects the update with a validation error.
  * **E2 — Missing Referenced Card ID:** If a linked character or location ID does not exist in the story registries, the domain rejects the invalid reference.

---

## UC-03: Draft Scene Prose Using an LLM Strategy
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A target `SceneCard` exists in the `Story`; a `PassageGenerator` strategy (`OllamaGenerator`, `OpenAIGenerator`, or `MockPassageGenerator` in tests) is configured.
* **Main Flow:**
  1. The user triggers prose generation for the active `SceneCard`.
  2. The domain checks the scene's state guard to confirm it is not `LOCKED`.
  3. `PassageGenerator` assembles prompt context from the active `SceneCard` (protagonist interaction, summary, `mood`, `emotional_valence`) and its linked `CharacterCard`(s), `LocationCard`(s), and relevant background/topic cards.
  4. The generator returns drafted prose, which updates the scene's text and transitions the `SceneCard` from `OUTLINED` to `DRAFTED` (or keeps/updates draft text according to the configured rule).
  5. `StoryRepository` persists the updated scene `.md` file.
* **Exception / Alternative Flows:**
  * **E1 — Scene is `LOCKED`:** The state guard blocks LLM generation and raises `SceneLockedError`; existing `prose_text` remains untouched.
  * **E2 — LLM Provider Unavailable or Timeout:** If Ollama or the OpenAI-compatible endpoint fails or times out, the generator raises a generation error without altering the scene's state or overwriting existing prose.

---

## UC-04: Reorder or Swap Scenes Non-Linearly and Inspect Emotional Arc
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A `Chapter` or `Story` contains one or more `SceneCard` entries with `emotional_valence` scores.
* **Main Flow:**
  1. The user drafts scenes in non-linear order (idea by idea, without starting from the end) and reorders or swaps scenes within a chapter (or reorders chapters within the `Story`).
  2. The domain updates the ordered sequence of scene references in `Chapter` (or chapter order in `Story`).
  3. `StoryRepository` immediately updates the persisted manifest/ordering on disk without losing any card content or prose.
  4. `Chapter` / `Story` computes the emotional progression across the ordered scenes so the UI can plot the emotional cycle (`-1.0` to `+1.0`) and highlight emotional swings (such as an *angry* scene dip).
* **Exception / Alternative Flows:**
  * **E1 — Invalid Target Index or Unknown Scene ID:** If a move/swap specifies an out-of-range position or a scene ID not present in the chapter, the domain rejects the operation and leaves the existing order intact.
  * **E2 — Manifest Persistence Failure:** If saving the updated order fails on disk, an error is raised and reported to the caller.

---

## UC-05: Transition Scene Lifecycle States (`OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`)
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A `SceneCard` exists in the `Story`.
* **Main Flow:**
  1. When prose is written or LLM-generated on an `OUTLINED` scene, the scene transitions to `DRAFTED`.
  2. After manual editing/refinement, the user transitions the scene to `REVISED`.
  3. Once finalized, the user transitions the scene to `LOCKED` so its prose is protected against accidental LLM overwrite.
  4. `StoryRepository` persists the updated lifecycle status in the scene's YAML frontmatter.
* **Exception / Alternative Flows:**
  * **E1 — Illegal State Transition or Guard Violation:** If an invalid transition is attempted (for example, jumping directly from `OUTLINED` to `LOCKED` without prose, or attempting LLM overwrite while `LOCKED`), the domain state machine rejects the transition with a domain exception.

---

## UC-06: Delete or Unlink a Character or Location Card Safely
* **Primary Actor:** Writer / Narrative Designer
* **Preconditions:** A `CharacterCard` or `LocationCard` exists in the `Story` and may be referenced by one or more `SceneCard`s.
* **Main Flow:**
  1. The user requests deletion of a `CharacterCard` or `LocationCard`.
  2. The domain checks all scenes referencing that card and verifies whether any referencing scene is in the `LOCKED` state.
  3. If no `LOCKED` scene blocks deletion (or under the unlink policy for unlocked scenes), the domain removes the card from the story registry and cleanly unlinks references across affected scenes.
  4. `StoryRepository` persists the removal and updated scene references on disk.
* **Exception / Alternative Flows:**
  * **E1 — Referenced by a `LOCKED` Scene (Blocked Deletion Policy):** If a `LOCKED` scene references the target card and the story invariant blocks deletion in that case, the domain rejects deletion with a domain exception and keeps the card and scene links intact.
