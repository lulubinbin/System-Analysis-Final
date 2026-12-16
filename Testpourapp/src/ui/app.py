from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from nicegui import ui

from src.domain.generators import MockPassageGenerator, OllamaGenerator, OpenAIGenerator, PassageGenerator
from src.domain.models import (
    Chapter,
    CharacterCard,
    DomainError,
    LocationCard,
    SceneCard,
    SceneStatus,
    Story,
    TopicCard,
)
from src.domain.repository import StoryRepository
from src.domain.service import StoryService


def _build_generator(provider: str, model: str, api_key: str, base_url: str) -> PassageGenerator:
    if provider == "Ollama":
        return OllamaGenerator(base_url=base_url or "http://localhost:11434", model=model or "llama3.1")
    if provider == "OpenAI":
        return OpenAIGenerator(
            api_key=api_key,
            model=model or "gpt-4o-mini",
            base_url=base_url or "https://api.openai.com/v1",
        )
    return MockPassageGenerator()


def _init_demo_story(repo: StoryRepository) -> Story:
    existing_dirs = [p for p in Path(repo.root_dir).iterdir() if p.is_dir() and (p / "story.md").exists()]
    if existing_dirs:
        return repo.load_story(sorted(existing_dirs)[-1])

    story = Story(title="Non-Linear Story Draft", background="Write idea by idea without starting at the end.")
    ch1 = Chapter(title="Chapter 1")
    story.chapters.append(ch1)
    story.add_card(TopicCard(title="", category="Blank Topic"))
    repo.save_story(story)
    return story


def create_app(data_dir: str | Path = "./story_data") -> None:
    repo = StoryRepository(data_dir)
    generator_holder: dict[str, PassageGenerator] = {"gen": MockPassageGenerator()}
    service = StoryService(repository=repo, generator=generator_holder["gen"])
    story: Story = _init_demo_story(repo)

    state = {
        "chapter_idx": 0 if story.chapters else -1,
        "selected_scene_id": next(iter(story.scenes.keys()), None),
    }

    def notify_error(exc: Exception) -> None:
        ui.notify(str(exc), type="negative")

    def notify_ok(msg: str) -> None:
        ui.notify(msg, type="positive")

    def active_chapter() -> Chapter | None:
        if not story.chapters or state["chapter_idx"] < 0 or state["chapter_idx"] >= len(story.chapters):
            return None
        return story.chapters[state["chapter_idx"]]

    def active_scene() -> SceneCard | None:
        sid = state["selected_scene_id"]
        if sid and sid in story.scenes:
            return story.scenes[sid]
        ch = active_chapter()
        if ch and ch.scene_ids:
            first_id = ch.scene_ids[0]
            if first_id in story.scenes:
                state["selected_scene_id"] = first_id
                return story.scenes[first_id]
        return next(iter(story.scenes.values()), None)

    @ui.refreshable
    def render_all() -> None:
        service.generator = generator_holder["gen"]
        ch = active_chapter()
        sc = active_scene()

        with ui.row().classes("w-full items-center justify-between q-pa-md bg-grey-2"):
            with ui.row().classes("items-center gap-3"):
                ui.label(story.title).classes("text-h5 text-weight-bold")
                ui.badge(f"{len(story.scenes)} scenes", color="primary")
            with ui.row().classes("items-center gap-2"):
                if story.chapters:
                    ch_options = {i: c.title for i, c in enumerate(story.chapters)}
                    ui.select(
                        options=ch_options,
                        value=state["chapter_idx"],
                        label="Active Chapter",
                        on_change=lambda e: (state.update({"chapter_idx": e.value}), render_all.refresh()),
                    ).classes("w-48")
                ui.button("New Chapter", on_click=lambda: add_chapter_dialog.open()).props("outline")
                ui.button("AI Assistant", icon="auto_awesome", on_click=lambda: ai_drawer.toggle())

        with ui.row().classes("w-full q-pa-md gap-4 items-start"):
            # Left column: Non-linear Outliner & Emotional Arc
            with ui.column().classes("w-1/3 gap-4"):
                with ui.card().classes("w-full"):
                    ui.label("Non-Linear Scene Outliner").classes("text-subtitle1 text-weight-bold")
                    ui.label("Draft idea by idea; reorder or swap scenes freely.").classes("text-caption text-grey-7")
                    if ch:
                        for idx, sid in enumerate(list(ch.scene_ids)):
                            scene_item = story.scenes.get(sid)
                            if not scene_item:
                                continue
                            with ui.row().classes("w-full items-center justify-between q-py-xs"):
                                label_txt = (
                                    f"{idx + 1}. {scene_item.title or '(Untitled)'} "
                                    f"[{scene_item.mood or 'no mood'} | {scene_item.emotional_valence:+.1f} | {scene_item.status.value}]"
                                )
                                ui.button(
                                    label_txt,
                                    on_click=lambda _e, s_id=sid: (
                                        state.update({"selected_scene_id": s_id}),
                                        render_all.refresh(),
                                    ),
                                ).props("flat align=left").classes("ellipsis max-w-xs")

                                with ui.row().classes("gap-1"):
                                    if idx > 0:
                                        ui.button(
                                            icon="arrow_upward",
                                            on_click=lambda _e, i=idx, c=ch: move_scene(c, i, i - 1),
                                        ).props("dense flat")
                                    if idx < len(ch.scene_ids) - 1:
                                        ui.button(
                                            icon="arrow_downward",
                                            on_click=lambda _e, i=idx, c=ch: move_scene(c, i, i + 1),
                                        ).props("dense flat")
                    else:
                        ui.label("Create a chapter to organize scenes.").classes("text-grey-6")

                with ui.card().classes("w-full"):
                    ui.label("Emotional Valence Arc (-1.0 to +1.0)").classes("text-subtitle1 text-weight-bold")
                    vals = ch.emotional_arc(story.scenes) if ch else [s.emotional_valence for s in story.scenes.values()]
                    with ui.matplotlib(figsize=(5, 2.4)):
                        fig, ax = plt.subplots(figsize=(5, 2.4))
                        if vals:
                            xs = list(range(1, len(vals) + 1))
                            ax.plot(xs, vals, marker="o")
                            ax.axhline(0.0, linestyle="--", linewidth=0.8)
                            ax.set_ylim(-1.1, 1.1)
                            ax.set_xticks(xs)
                            ax.set_xlabel("Scene Order")
                            ax.set_ylabel("Valence")
                        else:
                            ax.text(0.5, 0.5, "No scenes yet", ha="center", va="center")
                            ax.set_ylim(-1.1, 1.1)
                        fig.tight_layout()

            # Right column: Card Library Tabs & Active Scene Editor
            with ui.column().classes("w-2/3 gap-4"):
                with ui.card().classes("w-full"):
                    with ui.tabs().classes("w-full") as tabs:
                        tab_scene = ui.tab("Scene & Protagonist")
                        tab_chars = ui.tab("Characters")
                        tab_locs = ui.tab("Locations")
                        tab_topics = ui.tab("Blank / Topic Cards")

                    with ui.tab_panels(tabs, value=tab_scene).classes("w-full"):
                        with ui.tab_panel(tab_scene):
                            render_scene_panel(sc, ch)
                        with ui.tab_panel(tab_chars):
                            render_characters_panel()
                        with ui.tab_panel(tab_locs):
                            render_locations_panel()
                        with ui.tab_panel(tab_topics):
                            render_topics_panel()

    def move_scene(chapter: Chapter, idx_a: int, idx_b: int) -> None:
        try:
            new_order = list(chapter.scene_ids)
            new_order[idx_a], new_order[idx_b] = new_order[idx_b], new_order[idx_a]
            service.reorder_chapter_scenes(story, chapter.id, new_order)
            notify_ok("Scene order updated and saved.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def render_scene_panel(sc: SceneCard | None, ch: Chapter | None) -> None:
        with ui.row().classes("w-full justify-between items-center q-mb-sm"):
            ui.label("New Protagonist Interaction Scene").classes("text-subtitle2")
            ui.button("Add Scene", icon="add", on_click=lambda: create_scene(ch)).props("unelevated")

        if not sc:
            ui.label("No scene selected. Click 'Add Scene' to start.").classes("text-grey-6")
            return

        title_in = ui.input("Scene Title", value=sc.title).classes("w-full")
        with ui.row().classes("w-full gap-3"):
            mood_in = ui.input("Mood (e.g. angry, tense, calm)", value=sc.mood).classes("w-1/2")
            valence_in = ui.number(
                "Emotional Valence (-1.0 to +1.0)",
                value=sc.emotional_valence,
                min=-1.0,
                max=1.0,
                step=0.1,
            ).classes("w-1/2")

        char_options = {cid: c.name for cid, c in story.characters.items()}
        loc_options = {lid: l.name for lid, l in story.locations.items()}

        with ui.row().classes("w-full gap-3"):
            chars_sel = ui.select(
                options=char_options,
                multiple=True,
                value=[cid for cid in sc.character_ids if cid in char_options],
                label="Characters in Scene (Protagonist & Others)",
            ).classes("w-1/2")
            loc_sel = ui.select(
                options=loc_options,
                value=sc.location_id if sc.location_id in loc_options else None,
                label="Location",
            ).classes("w-1/2")

        summary_in = ui.textarea("Protagonist Interaction Summary", value=sc.summary).classes("w-full")
        prose_in = ui.textarea("Scene Prose", value=sc.prose_text).props("rows=6").classes("w-full")

        with ui.row().classes("w-full justify-between items-center q-mt-sm"):
            ui.label(f"Status: {sc.status.value}").classes("text-weight-bold")
            with ui.row().classes("gap-2"):
                ui.button("Save Scene", on_click=lambda: save_scene_edits(sc, title_in.value, mood_in.value, valence_in.value, chars_sel.value, loc_sel.value, summary_in.value, prose_in.value))
                ui.button("Mark Revised", on_click=lambda: run_scene_action(sc, "revised"))
                ui.button("Lock Scene", on_click=lambda: run_scene_action(sc, "lock"))
                ui.button("Unlock", on_click=lambda: run_scene_action(sc, "unlock")).props("flat")

    def create_scene(ch: Chapter | None) -> None:
        try:
            new_scene = SceneCard(title="New Protagonist Scene", mood="neutral", emotional_valence=0.0)
            story.add_card(new_scene)
            if ch is not None:
                ch.scene_ids.append(new_scene.id)
            repo.save_story(story)
            state["selected_scene_id"] = new_scene.id
            notify_ok("Scene created.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def save_scene_edits(
        sc: SceneCard,
        title: str,
        mood: str,
        valence: float | None,
        char_ids: list[str] | None,
        loc_id: str | None,
        summary: str,
        prose: str,
    ) -> None:
        try:
            sc.title = title or ""
            sc.mood = mood or ""
            sc.set_valence(0.0 if valence is None else float(valence))
            sc.character_ids = list(char_ids or [])
            sc.location_id = loc_id
            sc.summary = summary or ""
            if prose != sc.prose_text:
                sc.mark_drafted(prose)
            repo.save_story(story)
            notify_ok("Scene saved.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def run_scene_action(sc: SceneCard, action: str) -> None:
        try:
            if action == "revised":
                sc.mark_revised()
            elif action == "lock":
                sc.lock()
            elif action == "unlock":
                sc.unlock()
            repo.save_story(story)
            notify_ok(f"Scene status: {sc.status.value}")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def render_characters_panel() -> None:
        loc_opts = {lid: l.name for lid, l in story.locations.items()}
        c_name = ui.input("Name")
        c_bg = ui.input("Background Info")
        c_pers = ui.input("Personality")
        c_locs = ui.select(options=loc_opts, multiple=True, label="Associated Locations")
        ui.button(
            "Add Character",
            on_click=lambda: add_character(c_name.value, c_bg.value, c_pers.value, c_locs.value),
        )
        ui.separator()
        for c in story.characters.values():
            loc_names = ", ".join(story.locations[lid].name for lid in c.location_ids if lid in story.locations)
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(f"{c.name} — {c.background} [Locations: {loc_names or 'None'}]")
                ui.button(
                    icon="delete",
                    color="negative",
                    on_click=lambda _e, cid=c.id: delete_card(cid),
                ).props("flat")

    def add_character(name: str, bg: str, pers: str, loc_ids: list[str] | None) -> None:
        try:
            card = CharacterCard(
                name=name or "",
                background=bg or "",
                personality=pers or "",
                location_ids=list(loc_ids or []),
            )
            story.add_card(card)
            repo.save_story(story)
            notify_ok("Character added.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def render_locations_panel() -> None:
        l_name = ui.input("Location Name")
        l_atm = ui.input("Atmosphere")
        l_sens = ui.input("Sensory Details")
        ui.button("Add Location", on_click=lambda: add_location(l_name.value, l_atm.value, l_sens.value))
        ui.separator()
        for loc in story.locations.values():
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(f"{loc.name} — {loc.atmosphere} ({loc.sensory_details})")
                ui.button(
                    icon="delete",
                    color="negative",
                    on_click=lambda _e, lid=loc.id: delete_card(lid),
                ).props("flat")

    def add_location(name: str, atm: str, sens: str) -> None:
        try:
            card = LocationCard(name=name or "", atmosphere=atm or "", sensory_details=sens or "")
            story.add_card(card)
            repo.save_story(story)
            notify_ok("Location added.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def render_topics_panel() -> None:
        ui.label("Start from blank cards and rename them (e.g. History, Language, Geography, Background).").classes("text-caption text-grey-7")
        ui.button("Add Blank Topic Card", icon="note_add", on_click=lambda: add_blank_topic())
        ui.separator()
        for t in story.topics.values():
            with ui.card().classes("w-full q-mb-sm"):
                t_title = ui.input("Topic Title (rename freely)", value=t.title)
                t_cat = ui.input("Category", value=t.category)
                t_notes = ui.textarea("Background / Notes", value=t.notes).props("rows=2")
                with ui.row().classes("gap-2"):
                    ui.button(
                        "Save Topic",
                        on_click=lambda _e, card=t, ti=t_title, ci=t_cat, ni=t_notes: save_topic(card, ti.value, ci.value, ni.value),
                    )
                    ui.button("Delete", color="negative", on_click=lambda _e, tid=t.id: delete_card(tid)).props("flat")

    def add_blank_topic() -> None:
        try:
            t = TopicCard()
            story.add_card(t)
            repo.save_story(story)
            notify_ok("Blank topic card added.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def save_topic(card: TopicCard, title: str, cat: str, notes: str) -> None:
        try:
            card.rename(title or "", cat or "")
            card.notes = notes or ""
            repo.save_story(story)
            notify_ok("Topic card saved.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def delete_card(card_id: str) -> None:
        try:
            service.delete_card_safely(story, card_id, force_unlink=False)
            if state["selected_scene_id"] == card_id:
                state["selected_scene_id"] = next(iter(story.scenes.keys()), None)
            notify_ok("Card updated/removed.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    # New Chapter Dialog
    with ui.dialog() as add_chapter_dialog, ui.card():
        ch_title_in = ui.input("Chapter Title", value=f"Chapter {len(story.chapters) + 1}")
        ui.button(
            "Create",
            on_click=lambda: (
                story.chapters.append(Chapter(title=ch_title_in.value or "Untitled Chapter")),
                state.update({"chapter_idx": len(story.chapters) - 1}),
                repo.save_story(story),
                add_chapter_dialog.close(),
                render_all.refresh(),
            ),
        )

    # AI Passage Assistant Drawer
    with ui.right_drawer(value=False).props("bordered width=380") as ai_drawer:
        ui.label("AI Passage Assistant").classes("text-h6")
        provider_sel = ui.select(["Mock", "Ollama", "OpenAI"], value="Mock", label="Strategy")
        model_in = ui.input("Model", value="llama3.1")
        url_in = ui.input("Base URL", value="http://localhost:11434")
        key_in = ui.input("API Key (OpenAI)", password=True)

        def apply_strategy() -> None:
            generator_holder["gen"] = _build_generator(
                provider_sel.value or "Mock",
                model_in.value or "",
                key_in.value or "",
                url_in.value or "",
            )
            notify_ok(f"Generator set to {provider_sel.value}.")

        def trigger_draft() -> None:
            sc = active_scene()
            if not sc:
                notify_error(DomainError("No active scene selected."))
                return
            try:
                apply_strategy()
                service.draft_scene_prose(story, sc.id)
                notify_ok("Drafted scene prose via AI strategy.")
                render_all.refresh()
            except Exception as exc:
                notify_error(exc)

        ui.button("Apply Strategy", on_click=apply_strategy).props("outline")
        ui.button("Draft Active Scene Prose", icon="edit_note", on_click=trigger_draft).classes("q-mt-sm")

    render_all()


ui.run(title="Non-Linear Story & Scene Graph Editor", reload=False)
