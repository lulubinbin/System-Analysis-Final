from __future__ import annotations
import shutil

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from src.domain.models import (
    Chapter,
    CharacterCard,
    DomainValidationError,
    LocationCard,
    SceneCard,
    SceneStatus,
    Story,
    TopicCard,
)


def _dump_md_with_frontmatter(frontmatter: dict[str, Any], body: str) -> str:
    yaml_text = yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True).strip()
    cleaned_body = body.lstrip("\n")
    if cleaned_body:
        return f"---\n{yaml_text}\n---\n\n{cleaned_body}\n"
    return f"---\n{yaml_text}\n---\n"


def _parse_md_with_frontmatter(raw_text: str) -> tuple[dict[str, Any], str]:
    text = raw_text.lstrip("\ufeff")
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise DomainValidationError("Malformed YAML frontmatter in Markdown file.")
    _, yaml_block, body = parts
    loaded = yaml.safe_load(yaml_block)
    if loaded is None:
        meta: dict[str, Any] = {}
    elif isinstance(loaded, dict):
        meta = loaded
    else:
        raise DomainValidationError("YAML frontmatter root must be a mapping.")
    return meta, body.strip()


@dataclass
class StoryRepository:
    """Persists Story, chapters, and cards as Markdown + YAML frontmatter files."""

    root_dir: Path | str

    def _story_dir(self, story: Story) -> Path:
        return Path(self.root_dir) / story.id

    def save_manifest(self, story: Story) -> None:
        story_path = self._story_dir(story)
        story_path.mkdir(parents=True, exist_ok=True)
        manifest = {
            "id": story.id,
            "title": story.title,
            "chapters": [
                {
                    "id": ch.id,
                    "title": ch.title,
                    "scene_ids": list(ch.scene_ids),
                }
                for ch in story.chapters
            ],
            "character_ids": list(story.characters.keys()),
            "location_ids": list(story.locations.keys()),
            "scene_ids": list(story.scenes.keys()),
            "topic_ids": list(story.topics.keys()),
        }
        content = _dump_md_with_frontmatter(manifest, story.background)
        (story_path / "story.md").write_text(content, encoding="utf-8")

    def save_story(self, story: Story) -> None:
        story_path = self._story_dir(story)
        for subdir_name in ("characters", "locations", "scenes", "topics"):
            (story_path / subdir_name).mkdir(parents=True, exist_ok=True)

        self.save_manifest(story)

        for char in story.characters.values():
            md = _dump_md_with_frontmatter(char.to_dict(), char.notes)
            (story_path / "characters" / f"{char.id}.md").write_text(md, encoding="utf-8")

        for loc in story.locations.values():
            md = _dump_md_with_frontmatter(loc.to_dict(), loc.notes)
            (story_path / "locations" / f"{loc.id}.md").write_text(md, encoding="utf-8")

        for scene in story.scenes.values():
            md = _dump_md_with_frontmatter(scene.to_dict(), scene.prose_text)
            (story_path / "scenes" / f"{scene.id}.md").write_text(md, encoding="utf-8")

        for topic in story.topics.values():
            md = _dump_md_with_frontmatter(topic.to_dict(), topic.notes)
            (story_path / "topics" / f"{topic.id}.md").write_text(md, encoding="utf-8")

    def load_story(self, story_dir: Path | str) -> Story:
        base = Path(story_dir)
        manifest_path = base / "story.md"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Story manifest not found at {manifest_path}")

        meta, story_bg = _parse_md_with_frontmatter(manifest_path.read_text(encoding="utf-8"))
        story = Story(
            id=str(meta.get("id", base.name)),
            title=str(meta.get("title", "Untitled Story")),
            background=story_bg,
        )

        for loc_file in sorted((base / "locations").glob("*.md")):
            l_meta, l_body = _parse_md_with_frontmatter(loc_file.read_text(encoding="utf-8"))
            loc = LocationCard(
                id=str(l_meta.get("id", loc_file.stem)),
                title=str(l_meta.get("title", l_meta.get("name", ""))),
                name=str(l_meta.get("name", l_meta.get("title", ""))),
                atmosphere=str(l_meta.get("atmosphere", "")),
                sensory_details=str(l_meta.get("sensory_details", "")),
                notes=l_body,
            )
            story.add_card(loc)

        for char_file in sorted((base / "characters").glob("*.md")):
            c_meta, c_body = _parse_md_with_frontmatter(char_file.read_text(encoding="utf-8"))
            char = CharacterCard(
                id=str(c_meta.get("id", char_file.stem)),
                title=str(c_meta.get("title", c_meta.get("name", ""))),
                name=str(c_meta.get("name", c_meta.get("title", ""))),
                background=str(c_meta.get("background", "")),
                personality=str(c_meta.get("personality", "")),
                goals=list(c_meta.get("goals") or []),
                location_ids=list(c_meta.get("location_ids") or []),
                notes=c_body,
            )
            story.add_card(char)

        for scene_file in sorted((base / "scenes").glob("*.md")):
            s_meta, s_body = _parse_md_with_frontmatter(scene_file.read_text(encoding="utf-8"))
            status_raw = str(s_meta.get("status", SceneStatus.OUTLINED.value))
            scene = SceneCard(
                id=str(s_meta.get("id", scene_file.stem)),
                title=str(s_meta.get("title", "")),
                mood=str(s_meta.get("mood", "")),
                emotional_valence=float(s_meta.get("emotional_valence", 0.0)),
                summary=str(s_meta.get("summary", "")),
                prose_text=s_body,
                character_ids=list(s_meta.get("character_ids") or []),
                location_id=s_meta.get("location_id"),
                status=SceneStatus(status_raw),
            )
            story.add_card(scene)

        for topic_file in sorted((base / "topics").glob("*.md")):
            t_meta, t_body = _parse_md_with_frontmatter(topic_file.read_text(encoding="utf-8"))
            topic = TopicCard(
                id=str(t_meta.get("id", topic_file.stem)),
                title=str(t_meta.get("title", "")),
                category=str(t_meta.get("category", "")),
                notes=t_body,
            )
            story.add_card(topic)

        for ch_data in meta.get("chapters") or []:
            chapter = Chapter(
                id=str(ch_data["id"]),
                title=str(ch_data.get("title", "")),
                scene_ids=list(ch_data.get("scene_ids") or []),
            )
            story.chapters.append(chapter)

        return story

    def delete_story(self, story_id: str) -> None:
        target = Path(self.root_dir) / story_id
        if target.exists() and target.is_dir():
            shutil.rmtree(target)
