from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4


class SceneStatus(str, Enum):
    OUTLINED = "OUTLINED"
    DRAFTED = "DRAFTED"
    REVISED = "REVISED"
    LOCKED = "LOCKED"


class DomainError(Exception):
    """Base exception for domain invariant and rule violations."""


class SceneLockedError(DomainError):
    """Raised when attempting to overwrite prose or modify a LOCKED scene via LLM."""


class DomainValidationError(DomainError):
    """Raised when card fields or values violate domain constraints."""


class CardInUseError(DomainError):
    """Raised when deleting a card referenced by a LOCKED scene is forbidden."""


@dataclass
class StoryCard(ABC):
    title: str = ""
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """Serialize card fields for YAML frontmatter."""


@dataclass
class CharacterCard(StoryCard):
    name: str = ""
    background: str = ""
    personality: str = ""
    goals: list[str] = field(default_factory=list)
    location_ids: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.title and self.name:
            self.title = self.name
        self.validate()

    def validate(self) -> None:
        if not self.name.strip():
            raise DomainValidationError("CharacterCard requires a non-empty name.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "card_type": "character",
            "title": self.title or self.name,
            "name": self.name,
            "background": self.background,
            "personality": self.personality,
            "goals": list(self.goals),
            "location_ids": list(self.location_ids),
        }


@dataclass
class LocationCard(StoryCard):
    name: str = ""
    atmosphere: str = ""
    sensory_details: str = ""

    def __post_init__(self) -> None:
        if not self.title and self.name:
            self.title = self.name
        self.validate()

    def validate(self) -> None:
        if not self.name.strip():
            raise DomainValidationError("LocationCard requires a non-empty name.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "card_type": "location",
            "title": self.title or self.name,
            "name": self.name,
            "atmosphere": self.atmosphere,
            "sensory_details": self.sensory_details,
        }


@dataclass
class SceneCard(StoryCard):
    mood: str = ""
    emotional_valence: float = 0.0
    summary: str = ""
    prose_text: str = ""
    character_ids: list[str] = field(default_factory=list)
    location_id: str | None = None
    status: SceneStatus = SceneStatus.OUTLINED

    def __post_init__(self) -> None:
        self._validate_valence(self.emotional_valence)

    @staticmethod
    def _validate_valence(value: float) -> None:
        if not (-1.0 <= float(value) <= 1.0):
            raise DomainValidationError(
                f"emotional_valence must be between -1.0 and +1.0, got {value}."
            )

    def set_valence(self, value: float) -> None:
        if self.status == SceneStatus.LOCKED:
            raise SceneLockedError(f"Scene '{self.id}' is LOCKED and cannot be modified.")
        self._validate_valence(value)
        self.emotional_valence = float(value)

    def update_details(
        self,
        title: str,
        mood: str,
        valence: float,
        character_ids: list[str],
        location_id: str | None,
        summary: str,
        prose: str | None = None,
    ) -> None:
        if self.status == SceneStatus.LOCKED:
            raise SceneLockedError(f"Scene '{self.id}' is LOCKED and cannot be modified.")
        self.set_valence(valence)
        self.title = title
        self.mood = mood
        self.character_ids = list(character_ids)
        self.location_id = location_id
        self.summary = summary
        if prose is not None and prose != self.prose_text:
            self.mark_drafted(prose)

    def mark_drafted(self, prose: str, allow_llm_on_locked: bool = False) -> None:
        if self.status == SceneStatus.LOCKED and not allow_llm_on_locked:
            raise SceneLockedError(
                f"Scene '{self.id}' is LOCKED and cannot be overwritten."
            )
        if not prose.strip():
            raise DomainValidationError("Cannot transition to DRAFTED with empty prose.")
        self.prose_text = prose
        if self.status == SceneStatus.OUTLINED:
            self.status = SceneStatus.DRAFTED

    def mark_revised(self) -> None:
        if not self.prose_text.strip():
            raise DomainValidationError("Cannot mark scene as REVISED without prose.")
        if self.status == SceneStatus.LOCKED:
            raise SceneLockedError("Scene is LOCKED; unlock before revising.")
        self.status = SceneStatus.REVISED

    def lock(self) -> None:
        if not self.prose_text.strip():
            raise DomainValidationError("Cannot LOCK a scene with no prose.")
        self.status = SceneStatus.LOCKED

    def unlock(self) -> None:
        if self.status == SceneStatus.LOCKED:
            self.status = SceneStatus.REVISED

    def unlink_character(self, char_id: str) -> None:
        if char_id in self.character_ids:
            self.character_ids = [cid for cid in self.character_ids if cid != char_id]

    def unlink_location(self, loc_id: str) -> None:
        if self.location_id == loc_id:
            self.location_id = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "card_type": "scene",
            "title": self.title,
            "mood": self.mood,
            "emotional_valence": self.emotional_valence,
            "summary": self.summary,
            "character_ids": list(self.character_ids),
            "location_id": self.location_id,
            "status": self.status.value,
        }


@dataclass
class TopicCard(StoryCard):
    """Blank or renamable topic/background card (e.g., History, Language, Geography)."""

    category: str = ""

    def rename(self, new_title: str, new_category: str | None = None) -> None:
        self.title = new_title
        if new_category is not None:
            self.category = new_category

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "card_type": "topic",
            "title": self.title,
            "category": self.category,
        }


@dataclass
class Chapter:
    title: str
    id: str = field(default_factory=lambda: str(uuid4()))
    scene_ids: list[str] = field(default_factory=list)

    def reorder_scenes(self, new_order: list[str]) -> None:
        if set(new_order) != set(self.scene_ids) or len(new_order) != len(self.scene_ids):
            raise DomainValidationError(
                "new_order must contain the exact same scene IDs as the chapter."
            )
        self.scene_ids = list(new_order)

    def swap_scenes(self, index_a: int, index_b: int) -> None:
        n = len(self.scene_ids)
        if not (0 <= index_a < n and 0 <= index_b < n):
            raise DomainValidationError("Scene swap index out of range.")
        self.scene_ids[index_a], self.scene_ids[index_b] = (
            self.scene_ids[index_b],
            self.scene_ids[index_a],
        )

    def emotional_arc(self, scenes_by_id: dict[str, SceneCard]) -> list[float]:
        arc: list[float] = []
        for sid in self.scene_ids:
            scene = scenes_by_id.get(sid)
            if scene is not None:
                arc.append(scene.emotional_valence)
        return arc


@dataclass
class Story:
    title: str
    background: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    chapters: list[Chapter] = field(default_factory=list)
    characters: dict[str, CharacterCard] = field(default_factory=dict)
    locations: dict[str, LocationCard] = field(default_factory=dict)
    scenes: dict[str, SceneCard] = field(default_factory=dict)
    topics: dict[str, TopicCard] = field(default_factory=dict)

    def add_card(self, card: StoryCard) -> None:
        if isinstance(card, CharacterCard):
            self.characters[card.id] = card
        elif isinstance(card, LocationCard):
            self.locations[card.id] = card
        elif isinstance(card, SceneCard):
            self.scenes[card.id] = card
        elif isinstance(card, TopicCard):
            self.topics[card.id] = card
        else:
            raise DomainValidationError(f"Unsupported card type: {type(card).__name__}")

    def reorder_chapters(self, new_order: list[str]) -> None:
        current_ids = [ch.id for ch in self.chapters]
        if set(new_order) != set(current_ids) or len(new_order) != len(current_ids):
            raise DomainValidationError(
                "new_order must contain the exact same chapter IDs as the story."
            )
        by_id = {ch.id: ch for ch in self.chapters}
        self.chapters = [by_id[cid] for cid in new_order]

    def delete_chapter(self, chapter_id: str) -> None:
        chapter = next((c for c in self.chapters if c.id == chapter_id), None)
        if chapter is None:
            raise DomainError(f"Chapter '{chapter_id}' not found.")
        for sid in chapter.scene_ids:
            sc = self.scenes.get(sid)
            if sc is not None and sc.status == SceneStatus.LOCKED:
                raise SceneLockedError(
                    f"Cannot delete chapter '{chapter.title}': scene '{sc.title or sid}' is LOCKED."
                )
        for sid in list(chapter.scene_ids):
            self.scenes.pop(sid, None)
        self.chapters = [c for c in self.chapters if c.id != chapter_id]

    def delete_card(self, card_id: str, force_unlink: bool = False) -> None:
        if card_id in self.characters:
            referencing_locked = [
                sc for sc in self.scenes.values()
                if card_id in sc.character_ids and sc.status == SceneStatus.LOCKED
            ]
            if referencing_locked and not force_unlink:
                raise CardInUseError(
                    f"Cannot delete CharacterCard '{card_id}' referenced by a LOCKED scene."
                )
            for sc in self.scenes.values():
                if sc.status != SceneStatus.LOCKED or force_unlink:
                    sc.unlink_character(card_id)
            del self.characters[card_id]
            return

        if card_id in self.locations:
            referencing_locked = [
                sc for sc in self.scenes.values()
                if sc.location_id == card_id and sc.status == SceneStatus.LOCKED
            ]
            if referencing_locked and not force_unlink:
                raise CardInUseError(
                    f"Cannot delete LocationCard '{card_id}' referenced by a LOCKED scene."
                )
            for sc in self.scenes.values():
                if sc.status != SceneStatus.LOCKED or force_unlink:
                    sc.unlink_location(card_id)
            for ch_card in self.characters.values():
                if card_id in ch_card.location_ids:
                    ch_card.location_ids = [
                        lid for lid in ch_card.location_ids if lid != card_id
                    ]
            del self.locations[card_id]
            return

        if card_id in self.scenes:
            del self.scenes[card_id]
            for ch in self.chapters:
                ch.scene_ids = [sid for sid in ch.scene_ids if sid != card_id]
            return

        if card_id in self.topics:
            del self.topics[card_id]
            return

        raise DomainValidationError(f"Card '{card_id}' not found in story.")
