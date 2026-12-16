from __future__ import annotations

import pytest

from src.domain.generators import MockPassageGenerator, PassageGeneratorError
from src.domain.models import Chapter, CharacterCard, LocationCard, SceneCard, Story, TopicCard
from src.domain.repository import StoryRepository
from src.domain.service import StoryService


def test_tc07_non_linear_scene_reordering_persists_manifest(tmp_path) -> None:
    s1 = SceneCard(title="Idea 1 (Climax)", emotional_valence=-0.7, prose_text="Climax text")
    s2 = SceneCard(title="Idea 2 (Setup)", emotional_valence=0.2, prose_text="Setup text")
    chapter = Chapter(title="Chapter 1", scene_ids=[s1.id, s2.id])
    story = Story(title="Non-Linear Book", chapters=[chapter])
    story.add_card(s1)
    story.add_card(s2)

    repo = StoryRepository(tmp_path)
    service = StoryService(repository=repo, generator=MockPassageGenerator())
    service.reorder_chapter_scenes(story, chapter.id, [s2.id, s1.id])

    reloaded = repo.load_story(tmp_path / story.id)
    assert reloaded.chapters[0].scene_ids == [s2.id, s1.id]
    assert reloaded.scenes[s1.id].prose_text == "Climax text"
    assert reloaded.scenes[s2.id].prose_text == "Setup text"


def test_tc09_full_repository_round_trip(tmp_path) -> None:
    loc = LocationCard(name="Watchtower", atmosphere="Windy", sensory_details="Cold stone")
    char = CharacterCard(
        name="Dorian",
        background="Exiled cartographer",
        personality="Observant",
        goals=["Map the rift"],
        location_ids=[loc.id],
    )
    topic = TopicCard(title="Geography", category="World", notes="Sunken valleys")
    scene = SceneCard(
        title="Beacon Lit",
        mood="urgent",
        emotional_valence=0.5,
        summary="Dorian signals the valley.",
        character_ids=[char.id],
        location_id=loc.id,
    )
    chapter = Chapter(title="Ch 1", scene_ids=[scene.id])
    story = Story(
        title="Rift Chronicles",
        background="World background",
        chapters=[chapter],
    )
    for card in (loc, char, topic, scene):
        story.add_card(card)

    repo = StoryRepository(tmp_path)
    repo.save_story(story)
    loaded = repo.load_story(tmp_path / story.id)

    assert loaded.title == "Rift Chronicles"
    assert loaded.background == "World background"
    assert loaded.characters[char.id].name == "Dorian"
    assert loaded.locations[loc.id].atmosphere == "Windy"
    assert loaded.topics[topic.id].title == "Geography"
    assert loaded.scenes[scene.id].emotional_valence == pytest.approx(0.5)


def test_tc10_generator_failure_does_not_corrupt_scene(tmp_path) -> None:
    scene = SceneCard(title="Draft Attempt", summary="Test", prose_text="Original prose")
    story = Story(title="Error Handling")
    story.add_card(scene)

    service = StoryService(
        repository=StoryRepository(tmp_path),
        generator=MockPassageGenerator(should_fail=True),
    )

    with pytest.raises(PassageGeneratorError):
        service.draft_scene_prose(story, scene.id, persist=False)

    assert scene.prose_text == "Original prose"
