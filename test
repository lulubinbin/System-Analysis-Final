from __future__ import annotations

import pytest

from src.domain.models import (
    Chapter,
    CharacterCard,
    DomainValidationError,
    LocationCard,
    SceneCard,
    Story,
    TopicCard,
)
from src.domain.repository import StoryRepository


def test_tc01_blank_renamable_topic_card_persists(tmp_path) -> None:
    story = Story(title="Ash & Salt", background="Non-linear world notes")
    blank_topic = TopicCard()
    assert blank_topic.title == ""
    blank_topic.rename("History", "Worldbuilding")
    blank_topic.notes = "Ancient treaty broken three centuries ago."
    story.add_card(blank_topic)

    repo = StoryRepository(tmp_path)
    repo.save_story(story)
    reloaded = repo.load_story(tmp_path / story.id)

    assert blank_topic.id in reloaded.topics
    assert reloaded.topics[blank_topic.id].title == "History"
    assert reloaded.topics[blank_topic.id].category == "Worldbuilding"
    assert "Ancient treaty" in reloaded.topics[blank_topic.id].notes


def test_tc02_character_location_and_scene_links() -> None:
    story = Story(title="Harbor Dispute")
    harbor = LocationCard(name="Old Pier", atmosphere="Foggy", sensory_details="Wet rope")
    protagonist = CharacterCard(
        name="Mara",
        background="Former dock scout",
        personality="Stubborn",
        goals=["Recover the ledger"],
        location_ids=[harbor.id],
    )
    scene = SceneCard(
        title="Confrontation at Dawn",
        mood="angry",
        emotional_valence=-0.8,
        summary="Mara confronts the harbor master over missing cargo.",
        character_ids=[protagonist.id],
        location_id=harbor.id,
    )
    story.add_card(harbor)
    story.add_card(protagonist)
    story.add_card(scene)

    assert harbor.id in story.locations
    assert protagonist.location_ids == [harbor.id]
    assert story.scenes[scene.id].location_id == harbor.id
    assert protagonist.id in story.scenes[scene.id].character_ids


def test_tc03_emotional_valence_and_chapter_arc() -> None:
    s1 = SceneCard(title="Hope", mood="hopeful", emotional_valence=0.6)
    s2 = SceneCard(title="Betrayal", mood="angry", emotional_valence=-0.9)
    s3 = SceneCard(title="Resolution", mood="calm", emotional_valence=0.3)
    chapter = Chapter(title="Act I", scene_ids=[s1.id, s2.id, s3.id])
    scenes_by_id = {s.id: s for s in (s1, s2, s3)}

    assert chapter.emotional_arc(scenes_by_id) == pytest.approx([0.6, -0.9, 0.3])


@pytest.mark.parametrize("bad_valence", [-1.5, -1.01, 1.01, 2.5])
def test_tc04_out_of_range_valence_rejected(bad_valence: float) -> None:
    with pytest.raises(DomainValidationError):
        SceneCard(title="Invalid Valence", emotional_valence=bad_valence)
