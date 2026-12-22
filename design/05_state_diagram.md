# 05 — State Diagram (`SceneCard`)

```mermaid
stateDiagram-v2
    [*] --> OUTLINED : create SceneCard (emotional_valence in [-1.0, +1.0])

    OUTLINED --> DRAFTED : mark_drafted(prose) / LLM draft [prose non-empty]
    DRAFTED --> DRAFTED : mark_drafted(prose) / re-draft via LLM or manual edit [status != LOCKED]
    DRAFTED --> REVISED : mark_revised() [has_prose]
    REVISED --> REVISED : manual edit [status != LOCKED]
    REVISED --> DRAFTED : mark_drafted(prose) [status != LOCKED]
    REVISED --> LOCKED : lock() [has_prose]
    LOCKED --> REVISED : unlock() [explicit user action]

    note right of LOCKED
        Guard [status == LOCKED]:
        - LLM prose generation raises SceneLockedError
          and leaves prose_text untouched.
        - delete_chapter() and linked card deletion
          are blocked until unlock().
    end note

    OUTLINED --> [*]
    DRAFTED --> [*]
    REVISED --> [*]
```
