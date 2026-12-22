# 07 — Test Plan: Non-Linear Story & Scene Graph Editor

## 1. Test Environment & Rules
* **Runner:** `pytest` running completely offline (no live Ollama server, external network call, or cloud API key required).
* **Filesystem Isolation:** Use `tmp_path` fixtures so tests never pollute the repository or working tree.
* **LLM Isolation:** Use `MockPassageGenerator` to verify prompt/context assembly and state transitions deterministically.
* **Guard Verification Requirement:** Every state guard and domain invariant must have at least one negative test case that fails immediately if the guard is removed or bypassed.

---

## 2. Test Cases (`TC-xx`)

| ID | Target / Flow | Scenario Description | Expected Result |
| :--- | :--- | :--- | :--- |
| **TC-01** | Blank / Renamable Topic Cards | Create a blank topic card, rename it (e.g., *History* or *Character Background*), add notes, and save/reload via `StoryRepository`. | Card title, category/notes, and ID persist cleanly in Markdown + YAML frontmatter without data loss. |
| **TC-02** | Character & Location Classification & Editing | Create `LocationCard` (with `setting_type`: `Exterior`, `Interior`, `Transition`, `Other`) and `CharacterCard` (with `role`: `Protagonist`, `Antagonist`, `Supporting`, `Minor`, background, personality, `location_ids`), edit existing fields, and attach them to a protagonist `SceneCard`. | All attributes, edits, character-location associations, and scene links are stored and reloaded accurately. |
| **TC-03** | Emotional Valence & Chapter Arc | Create scenes with `mood` (including a negative/angry scene) and `emotional_valence` values within `[-1.0, +1.0]`; compute the chapter emotional arc. | Chapter returns the ordered valence sequence (`-1.0` to `+1.0`) matching scene order. |
| **TC-04** | Out-of-Range Valence Guard (Negative) | Attempt to set or create a `SceneCard` with `emotional_valence` outside `[-1.0, +1.0]` (e.g., `-1.5` or `2.0`). | Domain raises a `ValueError` (or domain validation error); invalid scene state is rejected. |
| **TC-05** | Lifecycle Progression (`OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`) | Progress a `SceneCard` from `OUTLINED` to `DRAFTED` (via prose or `MockPassageGenerator`), then `REVISED`, then `LOCKED`. | State transitions succeed in order and persist in YAML frontmatter. |
| **TC-06** | LLM Generation on `LOCKED` Scene Guard (Negative) | Attempt to draft or overwrite prose via `PassageGenerator` / `StoryService` while `SceneCard.status == LOCKED`. | Raises `SceneLockedError`; existing `prose_text` and `LOCKED` status remain completely unchanged. |
| **TC-07** | Non-Linear Scene Reordering & Manifest Persistence | Create scenes out of order, reorder/swap scenes in a `Chapter` (or chapters in `Story`), save via `StoryRepository`, and reload from disk. | New order is preserved on reload with all scene prose and card metadata intact. |
| **TC-08** | Safe Card Deletion / Unlinking | Delete a `CharacterCard`, `LocationCard`, or `TopicCard` referenced by unlocked scenes (and test deletion when referenced by a `LOCKED` scene). | On unlocked scenes, card is removed, scene references are unlinked, and `location_ids` on affected characters are cleaned; if referenced by a `LOCKED` scene, raises `SceneLockedError` and keeps card and links intact. |
| **TC-09** | Repository Round-Trip Integrity (`PyYAML`) | Save a full `Story` (chapters, characters, locations, scenes, topics) to `.md` files with YAML frontmatter and reload into a fresh `Story` instance. | All entities, relationships, statuses, and ordering match before and after reload. |
| **TC-10** | Generator Error Handling | Configure a failing `PassageGenerator` (raising an error/timeout) and invoke prose drafting on an unlocked scene. | Error propagates cleanly without corrupting scene prose or advancing state illegally. |
| **TC-11** | Chapter Creation & Renaming | Create a `Chapter` and rename it to a new valid title; persist and reload via `StoryRepository`. Also attempt creation/renaming with an empty or whitespace-only title. | Valid title updates and persists accurately; empty/whitespace-only title is rejected with a validation error. |
| **TC-12** | Safe Chapter Deletion (Positive & Negative) | Delete a `Chapter` containing only unlocked scenes via `delete_chapter()` / `delete_chapter_safely()`. Then attempt to delete a `Chapter` containing at least one `LOCKED` scene. | Unlocked chapter and its scenes are removed and persisted; chapter with a `LOCKED` scene raises `SceneLockedError` and remains intact with all its scenes. |
| **TC-13** | Illegal Lifecycle Transition Guard (Negative) | Attempt an invalid state transition (e.g., calling `lock()` directly on an `OUTLINED` scene without prose). | Domain state machine rejects the transition with a domain exception and keeps the current status unchanged. |
| **TC-14** | Empty Story / Empty Chapter State Handling | Initialize application state when no `Story` exists on disk, or after removing the last `Chapter` from a `Story`. | State initializes safely without raising `AttributeError` (`chapter_idx == -1`, `selected_scene_id is None`). |
