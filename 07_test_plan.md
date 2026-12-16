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
| **TC-02** | Character & Location Classification | Create `LocationCard` and `CharacterCard` entries linking characters to locations and background info; attach them to a protagonist `SceneCard`. | Character-location associations and scene links are stored and reloaded accurately. |
| **TC-03** | Emotional Valence & Chapter Arc | Create scenes with `mood` (including a negative/angry scene) and `emotional_valence` values within `[-1.0, +1.0]`; compute the chapter emotional arc. | Chapter returns the ordered valence sequence (`-1.0` to `+1.0`) matching scene order. |
| **TC-04** | Out-of-Range Valence Guard (Negative) | Attempt to set or create a `SceneCard` with `emotional_valence` outside `[-1.0, +1.0]` (e.g., `-1.5` or `2.0`). | Domain raises a `ValueError` (or domain validation error); invalid scene state is rejected. |
| **TC-05** | Lifecycle Progression (`OUTLINED` → `DRAFTED` → `REVISED` → `LOCKED`) | Progress a `SceneCard` from `OUTLINED` to `DRAFTED` (via prose or `MockPassageGenerator`), then `REVISED`, then `LOCKED`. | State transitions succeed in order and persist in YAML frontmatter. |
| **TC-06** | LLM Generation on `LOCKED` Scene Guard (Negative) | Attempt to draft or overwrite prose via `PassageGenerator` / `StoryService` while `SceneCard.status == LOCKED`. | Raises `SceneLockedError`; existing `prose_text` and `LOCKED` status remain completely unchanged. |
| **TC-07** | Non-Linear Scene Reordering & Manifest Persistence | Create scenes out of order, reorder/swap scenes in a `Chapter` (or chapters in `Story`), save via `StoryRepository`, and reload from disk. | New order is preserved on reload with all scene prose and card metadata intact. |
| **TC-08** | Safe Card Deletion / Unlinking | Delete a `CharacterCard` or `LocationCard` referenced by unlocked scenes (or blocked when referenced by a `LOCKED` scene per policy). | References are either cleanly unlinked across unlocked scenes or deletion raises a domain error when guarded by a `LOCKED` scene. |
| **TC-09** | Repository Round-Trip Integrity (`PyYAML`) | Save a full `Story` (chapters, characters, locations, scenes, topics) to `.md` files with YAML frontmatter and reload into a fresh `Story` instance. | All entities, relationships, statuses, and ordering match before and after reload. |
| **TC-10** | Generator Error Handling | Configure a failing `PassageGenerator` (raising an error/timeout) and invoke prose drafting on an unlocked scene. | Error propagates cleanly without corrupting scene prose or advancing state illegally. |
