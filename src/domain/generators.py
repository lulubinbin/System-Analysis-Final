from __future__ import annotations

import json
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass

from src.domain.models import CharacterCard, LocationCard, SceneCard, TopicCard


class PassageGeneratorError(Exception):
    """Raised when an LLM passage generator fails or times out."""


class PassageGenerator(ABC):
    """Strategy interface for drafting scene prose from linked domain cards."""

    def build_prompt(
        self,
        scene: SceneCard,
        characters: list[CharacterCard],
        locations: list[LocationCard],
        topics: list[TopicCard],
        story_background: str = "",
    ) -> str:
        char_lines = [
            f"- {c.name} (bg: {c.background}; personality: {c.personality}; goals: {', '.join(c.goals)})"
            for c in characters
        ]
        loc_lines = [
            f"- {l.name} (atmosphere: {l.atmosphere}; sensory: {l.sensory_details})"
            for l in locations
        ]
        topic_lines = [
            f"- [{t.category or 'Topic'}] {t.title}: {t.notes}"
            for t in topics
        ]
        return (
            f"Story background: {story_background}\n"
            f"Scene: {scene.title} | Mood: {scene.mood} | Valence: {scene.emotional_valence}\n"
            f"Summary: {scene.summary}\n"
            f"Notes: {scene.notes}\n"
            f"Characters:\n" + ("\n".join(char_lines) if char_lines else "- None") + "\n"
            f"Locations:\n" + ("\n".join(loc_lines) if loc_lines else "- None") + "\n"
            f"Topics:\n" + ("\n".join(topic_lines) if topic_lines else "- None") + "\n"
            "Draft a vivid scene passage grounded strictly in the above details."
        )

    @abstractmethod
    def generate_passage(
        self,
        scene: SceneCard,
        characters: list[CharacterCard],
        locations: list[LocationCard],
        topics: list[TopicCard],
        story_background: str = "",
    ) -> str:
        """Generate prose for the given scene."""


@dataclass
class MockPassageGenerator(PassageGenerator):
    """Offline deterministic generator for pytest unit tests."""

    canned_text: str = "A tense interaction unfolds between the protagonist and the scene."
    should_fail: bool = False

    def generate_passage(
        self,
        scene: SceneCard,
        characters: list[CharacterCard],
        locations: list[LocationCard],
        topics: list[TopicCard],
        story_background: str = "",
    ) -> str:
        if self.should_fail:
            raise PassageGeneratorError("MockPassageGenerator simulated failure.")
        _ = self.build_prompt(scene, characters, locations, topics, story_background)
        if self.canned_text:
            return self.canned_text
        names = ", ".join(c.name for c in characters) or "protagonist"
        return f"[{scene.mood or 'neutral'}] {scene.title}: {names} — {scene.summary}".strip()


@dataclass
class OllamaGenerator(PassageGenerator):
    """Local Ollama HTTP client strategy."""

    base_url: str = "http://localhost:11434"
    model: str = "llama3.1"
    timeout_seconds: float = 30.0

    def generate_passage(
        self,
        scene: SceneCard,
        characters: list[CharacterCard],
        locations: list[LocationCard],
        topics: list[TopicCard],
        story_background: str = "",
    ) -> str:
        prompt = self.build_prompt(scene, characters, locations, topics, story_background)
        payload = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return str(data.get("response", "")).strip()
        except Exception as exc:
            raise PassageGeneratorError(f"Ollama generation failed: {exc}") from exc


@dataclass
class OpenAIGenerator(PassageGenerator):
    """OpenAI-compatible chat completions HTTP client strategy."""

    api_key: str
    model: str = "gpt-4o-mini"
    base_url: str = "https://api.openai.com/v1"
    timeout_seconds: float = 30.0

    def generate_passage(
        self,
        scene: SceneCard,
        characters: list[CharacterCard],
        locations: list[LocationCard],
        topics: list[TopicCard],
        story_background: str = "",
    ) -> str:
        prompt = self.build_prompt(scene, characters, locations, topics, story_background)
        payload = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "You are a creative fiction drafting assistant."},
                    {"role": "user", "content": prompt},
                ],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                choices = data.get("choices", [])
                if not choices:
                    raise PassageGeneratorError("OpenAI response contained no choices.")
                content = choices[0].get("message", {}).get("content", "")
                return str(content).strip()
        except PassageGeneratorError:
            raise
        except Exception as exc:
            raise PassageGeneratorError(f"OpenAI generation failed: {exc}") from exc
