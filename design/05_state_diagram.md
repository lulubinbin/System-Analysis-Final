# 05 — State Diagram (`SceneCard`)

```mermaid
stateDiagram-v2
    [*] --> OUTLINED : create SceneCard (emotional_valence in [-1.0, +1.0])

    OUTLINED --> DRAFTED : write prose or LLM draft [prose non-empty]
    DRAFTED --> DRAFTED : re-draft via LLM or manual edit [status != LOCKED]
    DRAFTED --> REVISED : mark_revised() [has_prose]
    REVISED --> DRAFTED : reopen_draft() [status != LOCKED]
    REVISED --> LOCKED : lock() [has_prose]
    LOCKED --> REVISED : unlock() [explicit user action]

    note right of LOCKED
        Guard [status == LOCKED]:
        LLM prose generation raises SceneLockedError
        and leaves prose_text untouched.
    end note

    OUTLINED --> [*]
    DRAFTED --> [*]
    REVISED --> [*]
    LOCKED --> [*]
