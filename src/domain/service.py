from __future__ import annotations

from dataclasses import dataclass

from src.domain.generators import PassageGenerator
from src.domain.models import (
    CharacterCard,
    DomainValidationError,
    LocationCard,
    SceneCard,
    SceneLockedError,
    SceneStatus,
    Story,
    TopicCard,
)
from src.domain.repository import StoryRepository


@dataclass
class StoryService:
    """Application facade coordinating domain entities, repository persistence, and LLM generation."""

    repository: StoryRepository
    generator: PassageGenerator

    def draft_scene_prose(
        self,
        story: Story,
        scene_id: str,
        persist: bool = True,
    ) -> str:
        if scene_id not in story.scenes:
            raise DomainValidationError(f"Scene '{scene_id}' not found in story.")
        scene: SceneCard = story.scenes[scene_id]

        # Enforce LOCKED guard before invoking generator or mutating prose
        if scene.status == SceneStatus.LOCKED:
            raise SceneLockedError(
                f"Scene '{scene.id}' is LOCKED; prose cannot be overwritten."
            )

        linked_chars: list[CharacterCard] = [
            story.characters[cid] for cid in scene.character_ids if cid in story.characters
        ]
        linked_locs: list[LocationCard] = []
        if scene.location_id and scene.location_id in story.locations:
            linked_locs.append(story.locations[scene.location_id])
        for char in linked_chars:
            for lid in char.location_ids:
                if lid in story.locations and story.locations[lid] not in linked_locs:
                    linked_locs.append(story.locations[lid])

        linked_topics: list[TopicCard] = list(story.topics.values())

        drafted = self.generator.generate_passage(
            scene=scene,
            characters=linked_chars,
            locations=linked_locs,
            topics=linked_topics,
            story_background=story.background,
        )
        scene.mark_drafted(drafted)
        if persist:
            self.repository.save_story(story)
        return drafted

    def reorder_chapter_scenes(
        self,
        story: Story,
        chapter_id: str,
        new_order: list[str],
        persist: bool = True,
    ) -> None:
        chapter = next((ch for ch in story.chapters if ch.id == chapter_id), None)
        if chapter is None:
            raise DomainValidationError(f"Chapter '{chapter_id}' not found in story.")
        chapter.reorder_scenes(new_order)
        if persist:
            self.repository.save_story(story)

    def delete_card_safely(
        self,
        story: Story,
        card_id: str,
        force_unlink: bool = False,
        persist: bool = True,
    ) -> None:
        story.delete_card(card_id=card_id, force_unlink=force_unlink)
        if persist:
            self.repository.save_story(story)

