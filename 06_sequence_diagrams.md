# 06 — Sequence Diagrams

## Flow 1: Draft Scene Prose via LLM (with LOCKED Guard)

```mermaid
sequenceDiagram
    actor User
    participant UI as StoryService
    participant Story as Story / SceneCard
    participant Gen as PassageGenerator
    participant Repo as StoryRepository

    User->>UI: draft_scene_prose(story, scene_id)
    UI->>Story: get_scene(scene_id)
    Story-->>UI: scene
    alt scene.status == LOCKED
        UI-->>User: raise SceneLockedError (prose untouched)
    else scene.status != LOCKED
        UI->>Story: get_linked_cards(scene)
        Story-->>UI: characters, locations, topics
        UI->>Gen: generate_passage(scene, characters, locations, topics)
        Gen-->>UI: drafted_prose
        UI->>Story: scene.mark_drafted(drafted_prose)
        UI->>Repo: save_story(story)
        Repo-->>UI: ok
        UI-->>User: drafted_prose
    end
```

```mermaid
sequenceDiagram
    actor User
    participant UI as StoryService
    participant Chapter as Chapter
    participant Repo as StoryRepository

    User->>UI: reorder_chapter_scenes(story, chapter_id, new_order)
    UI->>Chapter: reorder_scenes(new_order)
    Chapter-->>UI: updated order
    UI->>Repo: save_manifest(story)
    Repo-->>UI: manifest persisted
    UI-->>User: success
    end
```


```mermaid
sequenceDiagram
    actor User
    participant UI as StoryService
    participant Story as Story
    participant Repo as StoryRepository

    User->>UI: delete_card_safely(story, card_id, force_unlink)
    UI->>Story: delete_card(card_id, force_unlink)
    alt referenced by LOCKED scene and not allowed
        Story-->>UI: raise DomainError
        UI-->>User: error feedback
    else allowed or unlinked
        Story-->>UI: card removed / references cleaned
        UI->>Repo: save_story(story)
        Repo-->>UI: ok
        UI-->>User: success
    end
```
