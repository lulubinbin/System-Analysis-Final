# 06 — Sequence Diagrams

## Flow 1: Draft Scene Prose via LLM (with LOCKED Guard)

```mermaid
sequenceDiagram
    actor User
    participant Service as StoryService
    participant Story as Story / SceneCard
    participant Gen as PassageGenerator
    participant Repo as StoryRepository

    User->>Service: draft_scene_prose(story, scene_id)
    Service->>Story: get_scene(scene_id)
    Story-->>Service: scene
    alt scene.status == LOCKED
        Service-->>User: raise SceneLockedError (prose untouched)
    else scene.status != LOCKED
        Service->>Story: get_linked_cards(scene)
        Story-->>Service: characters, locations, topics
        Service->>Gen: generate_passage(scene, characters, locations, topics)
        Gen-->>Service: drafted_prose
        Service->>Story: scene.mark_drafted(drafted_prose)
        Service->>Repo: save_story(story)
        Repo-->>Service: ok
        Service-->>User: drafted_prose
    end
```

## Flow 2: Reorder Chapter Scenes Non-Linearly

```mermaid
sequenceDiagram
    actor User
    participant Service as StoryService
    participant Chapter as Chapter
    participant Repo as StoryRepository

    User->>Service: reorder_chapter_scenes(story, chapter_id, new_order)
    Service->>Chapter: reorder_scenes(new_order)
    Chapter-->>Service: updated order
    Service->>Repo: save_manifest(story)
    Repo-->>Service: manifest persisted
    Service-->>User: success
```

## Flow 3: Delete Card Safely (Character, Location, or Blank Topic Card)

```mermaid
sequenceDiagram
    actor User
    participant Service as StoryService
    participant Story as Story
    participant Repo as StoryRepository

    User->>Service: delete_card_safely(story, card_id, force_unlink)
    Service->>Story: delete_card(card_id, force_unlink)
    alt referenced by LOCKED scene and not allowed
        Story-->>Service: raise SceneLockedError
        Service-->>User: error feedback (card and links kept)
    else allowed or unlinked
        Story-->>Service: card removed, scene refs & character location_ids cleaned
        Service->>Repo: save_story(story)
        Repo-->>Service: ok
        Service-->>User: success
    end
```

## Flow 4: Delete Chapter Safely (with Confirmation and LOCKED Guard)

```mermaid
sequenceDiagram
    actor User
    participant UI as NiceGUI UI
    participant Service as StoryService
    participant Story as Story
    participant Repo as StoryRepository

    User->>UI: click delete chapter
    UI-->>User: show confirmation dialog (title, scene count)
    alt user cancels
        User->>UI: cancel
        UI-->>User: no changes made
    else user confirms
        User->>UI: confirm deletion
        UI->>Service: delete_chapter_safely(story, chapter_id)
        Service->>Story: delete_chapter(chapter_id)
        alt chapter contains a LOCKED scene
            Story-->>Service: raise SceneLockedError
            Service-->>UI: error feedback
            UI-->>User: block deletion (chapter preserved)
        else no LOCKED scene in chapter
            Story-->>Service: chapter and its scenes removed
            Service->>Repo: save_story(story)
            Repo-->>Service: ok
            Service-->>UI: success
            UI-->>User: update selection (or empty state if none left)
        end
    end
```
