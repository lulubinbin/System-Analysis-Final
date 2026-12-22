# 04 — Class Diagram

```mermaid
classDiagram
    class SceneStatus {
        <<enumeration>>
        OUTLINED
        DRAFTED
        REVISED
        LOCKED
    }

    class StoryCard {
        <<abstract>>
        +str id
        +str title
        +str notes
        +to_dict() dict
    }

    class CharacterCard {
        +str name
        +str role
        +str background
        +str personality
        +list~str~ location_ids
        +validate() void
    }

    class LocationCard {
        +str name
        +str setting_type
        +str atmosphere
        +str sensory_details
        +validate() void
    }

    class SceneCard {
        +str mood
        +float emotional_valence
        +str summary
        +str prose_text
        +list~str~ character_ids
        +str location_id
        +SceneStatus status
        +mark_drafted(str prose) void
        +mark_revised() void
        +lock() void
        +unlock() void
        +unlink_character(str char_id) void
        +unlink_location(str loc_id) void
    }

    class TopicCard {
        +str category
        +rename(str new_title, str new_category) void
    }

    class Chapter {
        +str id
        +str title
        +list~str~ scene_ids
        +rename(str new_title) void
        +reorder_scenes(list~str~ new_order) void
        +swap_scenes(int index_a, int index_b) void
        +emotional_arc(dict scenes_by_id) list~float~
    }

    class Story {
        +str id
        +str title
        +str background
        +list~Chapter~ chapters
        +dict~str, CharacterCard~ characters
        +dict~str, LocationCard~ locations
        +dict~str, SceneCard~ scenes
        +dict~str, TopicCard~ topics
        +add_card(StoryCard card) void
        +add_chapter(Chapter chapter) void
        +rename_chapter(str chapter_id, str new_title) void
        +reorder_chapters(list~str~ new_order) void
        +delete_chapter(str chapter_id) void
        +delete_card(str card_id, bool force_unlink) void
    }

    class PassageGenerator {
        <<interface>>
        +generate_passage(SceneCard scene, list~CharacterCard~ characters, list~LocationCard~ locations, list~TopicCard~ topics) str
    }

    class OllamaGenerator {
        +str base_url
        +str model
        +generate_passage(...) str
    }

    class OpenAIGenerator {
        +str base_url
        +str model
        +str api_key
        +generate_passage(...) str
    }

    class MockPassageGenerator {
        +str canned_text
        +generate_passage(...) str
    }

    class StoryRepository {
        +str root_dir
        +save_story(Story story) void
        +load_story(str story_dir) Story
        +save_manifest(Story story) void
    }

    class StoryService {
        +StoryRepository repository
        +PassageGenerator generator
        +draft_scene_prose(Story story, str scene_id) str
        +reorder_chapter_scenes(Story story, str chapter_id, list~str~ new_order) void
        +delete_chapter_safely(Story story, str chapter_id) void
        +delete_card_safely(Story story, str card_id, bool force_unlink) void
    }

    StoryCard <|-- CharacterCard
    StoryCard <|-- LocationCard
    StoryCard <|-- SceneCard
    StoryCard <|-- TopicCard

    SceneCard --> SceneStatus : status
    Story "1" *-- "0..*" Chapter : chapters
    Story "1" *-- "0..*" CharacterCard : characters
    Story "1" *-- "0..*" LocationCard : locations
    Story "1" *-- "0..*" SceneCard : scenes
    Story "1" *-- "0..*" TopicCard : topics

    Chapter --> SceneCard : scene_ids
    SceneCard --> CharacterCard : character_ids
    SceneCard --> LocationCard : location_id
    CharacterCard --> LocationCard : location_ids

    PassageGenerator <|.. OllamaGenerator
    PassageGenerator <|.. OpenAIGenerator
    PassageGenerator <|.. MockPassageGenerator

    StoryService --> StoryRepository
    StoryService --> PassageGenerator
    StoryService --> Story
```
