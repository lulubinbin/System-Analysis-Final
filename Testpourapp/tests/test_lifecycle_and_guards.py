from __future__ import annotations

import pytest

from src.domain.generators import MockPassageGenerator
from src.domain.models import (
    CardInUseError,
    CharacterCard,
    LocationCard,
    SceneCard,
    SceneLockedError,
    SceneStatus,
    Story,
)
from src.domain.repository import StoryRepository
from src.domain.service import StoryService


def test_tc05_lifecycle_progression_outlined_to_locked(tmp_path) -> None:
    scene = SceneCard(title="Opening", mood="tense", emotional_valence=-0.2)
    assert scene.status == SceneStatus.OUTLINED

    scene.mark_drafted("First draft line.")
    assert scene.status == SceneStatus.DRAFTED

    scene.mark_revised()
    assert scene.status == SceneStatus.REVISED

    scene.lock()
    assert scene.status == SceneStatus.LOCKED

    story = Story(title="Test Story")
    story.add_card(scene)
    repo = StoryRepository(tmp_path)
    repo.save_story(story)
    reloaded = repo.load_story(tmp_path / story.id)
    assert reloaded.scenes[scene.id].status == SceneStatus.LOCKED


def test_tc06_llm_generation_blocked_on_locked_scene(tmp_path) -> None:
    story = Story(title="Locked Guard Story")
    scene = SceneCard(
        title="Final Vow",
        mood="resolute",
        emotional_valence=0.7,
        prose_text="Locked canon line.",
        status=SceneStatus.LOCKED,
    )
    story.add_card(scene)

    service = StoryService(
        repository=StoryRepository(tmp_path),
        generator=MockPassageGenerator(canned_text="Should never overwrite."),
    )

    with pytest.raises(SceneLockedError):
        scene.mark_drafted("Direct overwrite attempt.")

    assert scene.prose_text == "Locked canon line."
    assert scene.status == SceneStatus.LOCKED

    # Service also rejects drafting a locked scene
    with pytest.raises(Exception):
        service.draft_scene_prose(story, scene.id, persist=False)


def test_tc08_card_deletion_guard_and_unlink(tmp_path) -> None:
    story = Story(title="Deletion Rules")
    loc_locked = LocationCard(name="Citadel")
    loc_free = LocationCard(name="Tavern")
    locked_scene = SceneCard(
        title="Siege",
        prose_text="Immutable siege text.",
        location_id=loc_locked.id,
        status=SceneStatus.LOCKED,
    )
    open_scene = SceneCard(
        title="Rumors",
        location_id=loc_free.id,
        status=SceneStatus.OUTLINED,
    )
    story.add_card(loc_locked)
    story.add_card(loc_free)
    story.add_card(locked_scene)
    story.add_card(open_scene)

    service = StoryService(
        repository=StoryRepository(tmp_path),
        generator=MockPassageGenerator(),
    )

    with pytest.raises(CardInUseError):
        service.delete_card_safely(story, loc_locked.id, force_unlink=False)

    service.delete_card_safely(story, loc_free.id, force_unlink=False)
    assert loc_free.id not in story.locations
    assert story.scenes[open_scene.id].location_id is None
