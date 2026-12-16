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


CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap');

body {
    background-color: #FAF9F7;
    color: #1F1D24;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    margin: 0;
}
.font-serif-editorial {
    font-family: 'Newsreader', Georgia, serif;
}
.editorial-card {
    background-color: #FFFFFF;
    border: 1px solid #EAE6E1;
    border-radius: 14px;
    box-shadow: 0 1px 3px rgba(24, 20, 32, 0.03);
}
.sub-card {
    background-color: #FFFFFF;
    border: 1px solid #EAE6E1;
    border-radius: 12px;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.sub-card:hover {
    border-color: #D0C7E3;
}
.scene-row {
    border: 1px solid #ECE8E3;
    border-radius: 10px;
    background-color: #FFFFFF;
    transition: all 0.15s ease;
    cursor: pointer;
}
.scene-row:hover {
    border-color: #C7BBE0;
    background-color: #FCFBFE;
}
.scene-row-active {
    border: 1.5px solid #6E52B5 !important;
    background-color: #F6F3FC !important;
}
.pill-tab {
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 500;
    color: #5C5866;
    cursor: pointer;
    transition: all 0.15s ease;
}
.pill-tab:hover {
    background-color: #F3F0F8;
    color: #3B286B;
}
.pill-tab-active {
    background-color: #EFEAF8 !important;
    color: #4D3589 !important;
    font-weight: 600;
}
.section-kicker {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #7D7887;
}
.badge-soft {
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.q-field--outlined .q-field__control {
    border-radius: 9px !important;
    background-color: #FFFFFF;
}
.q-field--outlined .q-field__control:before {
    border-color: #E2DDD7 !important;
}
"""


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


def _list_stories(repo: StoryRepository) -> list[Story]:
    root = Path(repo.root_dir)
    root.mkdir(parents=True, exist_ok=True)
    stories: list[Story] = []
    for d in sorted(root.iterdir()):
        if d.is_dir() and (d / "story.md").exists():
            stories.append(repo.load_story(d))
    return stories


def _init_demo_story(repo: StoryRepository) -> Story:
    root = Path(repo.root_dir)
    root.mkdir(parents=True, exist_ok=True)
    existing_dirs = [p for p in root.iterdir() if p.is_dir() and (p / "story.md").exists()]
    if existing_dirs:
        return repo.load_story(sorted(existing_dirs)[-1])

    story = Story(
        title="The Salt Meridian",
        background="A maritime mystery unfolding along a fog-bound breakwater and its forgotten archives.",
    )
    loc1 = LocationCard(
        name="East Breakwater",
        atmosphere="Exposed and watchful. Fog makes the end of the pier feel cut off from the harbor.",
        sensory_details="Salt crust on the iron rail, a lantern that smells of warm oil, and waves knocking under the stone.",
    )
    loc2 = LocationCard(
        name="Harbor Archive",
        atmosphere="A hushed refuge with a sense that nothing inside is ever truly forgotten.",
        sensory_details="Waxed drawers, damp wool drying by the stove, and chart paper that crackles when unfolded.",
    )
    char1 = CharacterCard(
        name="Mara Vale",
        background="A former hydrographer returning to the harbor to trace her missing brother's route.",
        personality="Observant and stubborn. She asks precise questions when she's afraid.",
        goals=["Recover the missing survey ledger"],
        location_ids=[loc1.id, loc2.id],
    )
    char2 = CharacterCard(
        name="Ivo Senn",
        background="The breakwater's lantern keeper. He has tended the harbor lights for twenty-three winters.",
        personality="Quietly defiant. He answers questions with warnings, but keeps his promises.",
        goals=["Protect the old beacon logs"],
        location_ids=[loc1.id],
    )
    s1 = SceneCard(
        title="The Fog Bell",
        mood="Uneasy",
        emotional_valence=-0.30,
        summary="Mara arrives on the evening ferry as the harbor bell tolls out of sequence.",
        character_ids=[char1.id],
        location_id=loc1.id,
        status=SceneStatus.OUTLINED,
    )
    s2 = SceneCard(
        title="The Lantern Keeper",
        mood="Wary",
        emotional_valence=0.25,
        summary="Mara presses Ivo about the unlit beacon. His warning turns their wary exchange into a reluctant alliance.",
        prose_text=(
            "The fog came in low over the breakwater, swallowing the stones one by one. "
            "Mara could hear the sea below her, working at the joints like a patient hand.\n\n"
            "At the end of the pier a lantern burned, though no one had lit it.\n\n"
            "\"You're early,\" said Ivo. He stood with his back to the tower, his coat dark at the shoulders. "
            "\"That's not the same as being safe.\""
        ),
        character_ids=[char1.id, char2.id],
        location_id=loc1.id,
        status=SceneStatus.DRAFTED,
    )
    s3 = SceneCard(
        title="Letters Below Deck",
        mood="Foreboding",
        emotional_valence=-0.65,
        summary="Hidden oilskin packets in the archive reveal altered tide tables from the night of the wreck.",
        prose_text="Beneath the third drawer lay three oilskin envelopes bound in tarred twine, every tide mark rewritten in red ink.",
        character_ids=[char1.id],
        location_id=loc2.id,
        status=SceneStatus.REVISED,
    )
    s4 = SceneCard(
        title="A Shore Without Maps",
        mood="Hopeful",
        emotional_valence=0.70,
        summary="At first light, Mara and Ivo chart the vanished causeway before the spring tide turns.",
        prose_text="Dawn broke silver across the shoals, revealing the stone spine of the old causeway just beneath the swell.",
        character_ids=[char1.id, char2.id],
        location_id=loc1.id,
        status=SceneStatus.LOCKED,
    )
    t1 = TopicCard(
        title="History",
        category="Worldbuilding",
        notes="The old beacon went dark on the night the treaty was signed. The harbor records give no reason.",
    )
    t2 = TopicCard(
        title="Language",
        category="Worldbuilding",
        notes="Keepers say \"take the light\" instead of \"take the watch.\" Mara still uses the old inland phrase.",
    )
    t3 = TopicCard(
        title="Geography",
        category="Worldbuilding",
        notes="At low tide a stone causeway links the eastern reef to the breakwater. On newer maps it's gone.",
    )
    t4 = TopicCard(title="", category="Notebook", notes="")

    for card in (loc1, loc2, char1, char2, s1, s2, s3, s4, t1, t2, t3, t4):
        story.add_card(card)

    ch1 = Chapter(title="Chapter 01 · Harbor Arrival", scene_ids=[s1.id])
    ch2 = Chapter(title="Chapter 02 · The Crossing", scene_ids=[s1.id, s2.id, s3.id, s4.id])
    story.chapters.extend([ch1, ch2])
    repo.save_story(story)
    return story


def _status_badge_style(status: SceneStatus) -> str:
    if status == SceneStatus.DRAFTED:
        return "background-color: #EDE8F8; color: #523B8C;"
    if status == SceneStatus.REVISED:
        return "background-color: #E3F3EA; color: #236B48;"
    if status == SceneStatus.LOCKED:
        return "background-color: #ECE9F1; color: #4A4458;"
    return "background-color: #F2EFE9; color: #6E6875;"


def create_app(data_dir: str | Path = "./story_data") -> None:
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")

    repo = StoryRepository(data_dir)
    generator_holder: dict[str, PassageGenerator] = {"gen": MockPassageGenerator()}
    service = StoryService(repository=repo, generator=generator_holder["gen"])
    existing_stories = _list_stories(repo)
    initial_story: Story | None = existing_stories[-1] if existing_stories else None
    stories_by_id: dict[str, Story] = {s.id: s for s in existing_stories}
    if initial_story is not None:
        stories_by_id[initial_story.id] = initial_story
    story_holder: dict[str, Story | None] = {"current": initial_story}

    def current_story() -> Story | None:
        return story_holder["current"]

    state: dict[str, object] = {
        "chapter_idx": (len((current_story().chapters if current_story() is not None else [])) - 1 if (current_story().chapters if current_story() is not None else []) else -1) if current_story() is not None else -1,
        "selected_scene_id": (
            (
                (current_story().chapters if current_story() is not None else [])[-1].scene_ids[0]
                if (current_story().chapters if current_story() is not None else []) and (current_story().chapters if current_story() is not None else [])[-1].scene_ids
                else next(iter((current_story().scenes if current_story() is not None else {}).keys()), None)
            )
            if current_story() is not None
            else None
        ),
        "active_tab": "scene",
        "strategy": "Mock",
        "model": "mock-writer",
        "base_url": "http://localhost:11434",
        "api_key": "",
        "save_label": "All changes saved",
        "warning_banner": "",
    }

    def notify_error(exc: Exception) -> None:
        state["warning_banner"] = str(exc)
        ui.notify(str(exc), type="negative")

    def notify_ok(msg: str) -> None:
        state["save_label"] = "All changes saved"
        state["warning_banner"] = ""
        ui.notify(msg, type="positive")

    def active_chapter() -> Chapter | None:
        st = current_story()
        if st is None:
            return None
        idx = int(state["chapter_idx"])  # type: ignore[arg-type]
        if not st.chapters or idx < 0 or idx >= len(st.chapters):
            return None
        return st.chapters[idx]

    def scene_origin(sc: SceneCard | None) -> tuple[int, int]:
        if sc is None:
            return (0, 0)
        ch = active_chapter()
        if ch and sc.id in ch.scene_ids:
            return (int(state["chapter_idx"]) + 1, ch.scene_ids.index(sc.id) + 1)
        for c_idx, chapter in enumerate(current_story().chapters):
            if sc.id in chapter.scene_ids:
                return (c_idx + 1, chapter.scene_ids.index(sc.id) + 1)
        all_ids = list(current_story().scenes.keys())
        return (0, all_ids.index(sc.id) + 1 if sc.id in all_ids else 1)

    def active_scene() -> SceneCard | None:
        st = current_story()
        if st is None:
            return None
        sid = state["selected_scene_id"]
        if isinstance(sid, str) and sid in st.scenes:
            return st.scenes[sid]
        ch = active_chapter()
        if ch and ch.scene_ids:
            first_id = ch.scene_ids[0]
            if first_id in st.scenes:
                state["selected_scene_id"] = first_id
                return st.scenes[first_id]
        return next(iter(st.scenes.values()), None)

    # AI Passage Assistant Right Drawer (matches screenshot 4)
    with ui.right_drawer(value=False, fixed=True).style(
        "background-color: #F4F2F7; border-left: 1px solid #E5E0EC; width: 340px; padding: 20px;"
    ) as ai_drawer:
        with ui.row().classes("w-full items-center justify-between q-mb-md"):
            with ui.element("div").style(
                "width: 34px; height: 34px; border-radius: 9px; background-color: #E8E1F5; "
                "display: flex; align-items: center; justify-content: center;"
            ):
                ui.icon("auto_awesome").style("color: #523B8C; font-size: 18px;")
            ui.button(icon="close", on_click=ai_drawer.hide).props("flat round dense").style("color: #6B6575;")

        ui.label("AI Passage Assistant").classes("font-serif-editorial").style(
            "font-size: 22px; font-weight: 500; color: #1F1D24; line-height: 1.2;"
        )
        ui.label("Draft a passage from the notes and relationships in your active scene.").style(
            "font-size: 12.5px; color: #6B6575; margin-top: 4px; margin-bottom: 18px;"
        )

        @ui.refreshable
        def render_ai_drawer_body() -> None:
            sc = active_scene()
            ch = active_chapter()

            ui.label("LLM STRATEGY").classes("section-kicker q-mb-xs")
            with ui.row().classes("w-full no-wrap gap-1 q-mb-md").style(
                "background-color: #EAE6F0; padding: 4px; border-radius: 10px;"
            ):
                for strat in ("Mock", "Ollama", "OpenAI"):
                    is_sel = state["strategy"] == strat
                    btn = ui.button(
                        strat,
                        on_click=lambda _e, s=strat: select_strategy(s),
                    ).props("flat dense no-caps").classes("col")
                    if is_sel:
                        btn.style(
                            "background-color: #FFFFFF; color: #1F1D24; font-weight: 600; "
                            "border-radius: 7px; box-shadow: 0 1px 2px rgba(0,0,0,0.06);"
                        )
                    else:
                        btn.style("color: #635D6E; font-weight: 500;")

            ui.label("Model").style("font-size: 12px; font-weight: 600; color: #2D2A33; margin-bottom: 4px;")
            model_in = ui.input(value=str(state["model"])).props("outlined dense").classes("w-full q-mb-md")
            model_in.on_value_change(lambda e: state.update({"model": e.value or ""}))

            ui.label("Endpoint").style("font-size: 12px; font-weight: 600; color: #2D2A33; margin-bottom: 4px;")
            if state["strategy"] == "Mock":
                ui.input(value="Not required in Mock mode").props("outlined dense readonly").classes("w-full")
            else:
                url_in = ui.input(value=str(state["base_url"])).props("outlined dense").classes("w-full")
                url_in.on_value_change(lambda e: state.update({"base_url": e.value or ""}))

            if state["strategy"] == "OpenAI":
                ui.label("API Key").style("font-size: 12px; font-weight: 600; color: #2D2A33; margin-top: 10px; margin-bottom: 4px;")
                key_in = ui.input(value=str(state["api_key"]), password=True).props("outlined dense").classes("w-full")
                key_in.on_value_change(lambda e: state.update({"api_key": e.value or ""}))

            ui.label("Ollama and OpenAI use an endpoint.").style(
                "font-size: 11.5px; color: #7B7585; margin-top: 6px; margin-bottom: 16px;"
            )

            # Draft Context summary box
            with ui.column().classes("w-full q-pa-md q-mb-md").style(
                "background-color: #FFFFFF; border: 1px solid #E5E0EC; border-radius: 10px; gap: 4px;"
            ):
                ui.label("DRAFT CONTEXT").classes("section-kicker")
                if sc:
                    ch_num, sc_num = scene_origin(sc)
                    prefix = f"Ch {ch_num:02d} · {sc_num:02d}" if ch_num > 0 else f"{sc_num:02d}"
                    ui.label(f"{prefix} · {sc.title or 'Untitled Scene'}").style(
                        "font-size: 13px; font-weight: 600; color: #1F1D24;"
                    )
                    linked_names = [
                        current_story().characters[cid].name for cid in sc.character_ids if cid in current_story().characters
                    ]
                    if sc.location_id and sc.location_id in current_story().locations:
                        linked_names.append(current_story().locations[sc.location_id].name)
                    ui.label(" · ".join(linked_names) if linked_names else "No linked cards").style(
                        "font-size: 11.5px; color: #756F80;"
                    )
                else:
                    ui.label("No active scene selected").style("font-size: 12.5px; color: #756F80;")

            ui.button(
                "Draft Active Scene Prose",
                icon="auto_awesome",
                on_click=trigger_draft,
            ).props("unelevated no-caps").classes("w-full").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; "
                "padding: 9px 14px; font-weight: 600; font-size: 13px;"
            )

            ui.label(
                "Generated passages are suggestions. Review them before locking your manuscript."
            ).style("font-size: 11.5px; color: #7B7585; margin-top: 10px; line-height: 1.4;")

        def select_strategy(strat: str) -> None:
            state["strategy"] = strat
            if strat == "Mock":
                state["model"] = "mock-writer"
            elif strat == "Ollama":
                state["model"] = "llama3.1"
                state["base_url"] = "http://localhost:11434"
            elif strat == "OpenAI":
                state["model"] = "gpt-4o-mini"
                state["base_url"] = "https://api.openai.com/v1"
            render_ai_drawer_body.refresh()

        def trigger_draft() -> None:
            sc = active_scene()
            if not sc:
                notify_error(DomainError("No active scene selected."))
                return
            try:
                generator_holder["gen"] = _build_generator(
                    str(state["strategy"]),
                    str(state["model"]),
                    str(state["api_key"]),
                    str(state["base_url"]),
                )
                service.generator = generator_holder["gen"]
                service.draft_scene_prose(current_story(), sc.id)
                notify_ok("Drafted scene prose via AI strategy.")
                render_all.refresh()
                render_ai_drawer_body.refresh()
            except Exception as exc:
                notify_error(exc)
                render_all.refresh()

        render_ai_drawer_body()

    @ui.refreshable
    def render_all() -> None:
        service.generator = generator_holder["gen"]
        st = current_story()
        if st is None:
            with ui.column().classes("w-full items-center justify-center").style("min-height: 85vh; gap: 16px;"):
                ui.label("No stories available").classes("font-serif-editorial").style(
                    "font-size: 28px; font-weight: 500; color: #1F1D24;"
                )
                ui.button(
                    "+ New Story",
                    on_click=lambda: open_new_story_dialog(),
                ).props("unelevated no-caps").style(
                    "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; "
                    "font-weight: 600; padding: 10px 22px; font-size: 14px;"
                )
            return

        ch = active_chapter()
        sc = active_scene()

        # Top Metadata Strip
        with ui.row().classes("w-full items-center justify-between px-6 py-2").style(
            "border-bottom: 1px solid #ECE8E2; background-color: #FAF9F7;"
        ):
            with ui.row().classes("items-center gap-2"):
                ui.icon("auto_stories").style("color: #6B6575; font-size: 15px;")
                ui.label("NON-LINEAR STORY & SCENE GRAPH EDITOR").classes("section-kicker")
            with ui.row().classes("items-center gap-1"):
                ui.icon("check").style("color: #5C8A72; font-size: 14px;")
                ui.label(str(state["save_label"])).style("font-size: 12px; color: #6E6875;")

        # Main Story Header Bar
        with ui.row().classes("w-full items-center justify-between px-6 py-4").style(
            "border-bottom: 1px solid #ECE8E2; background-color: #FAF9F7;"
        ):
            with ui.row().classes("items-center gap-3"):
                if len(stories_by_id) > 1:
                    ui.select(
                        options={sid: s.title for sid, s in stories_by_id.items()},
                        value=current_story().id,
                        on_change=lambda e: switch_story(e.value),
                    ).props("outlined dense").style("min-width: 190px; background-color: #FFFFFF;")
                ui.label(current_story().title).classes("font-serif-editorial").style(
                    "font-size: 28px; font-weight: 500; color: #1F1D24; letter-spacing: -0.01em;"
                )
                ui.button(
                    icon="edit",
                    on_click=open_rename_story_dialog,
                ).props("flat round dense size=sm").style("color: #6B6575;")
                ui.button(
                    icon="delete_outline",
                    on_click=open_delete_story_dialog,
                ).props("flat round dense size=sm").style("color: #A63A3A;")
                ui.button(
                    "+ New Story",
                    on_click=lambda: open_new_story_dialog(),
                ).props("outlined dense no-caps").style(
                    "color: #523B8C; border-color: #D7CEEA; border-radius: 8px; padding: 3px 10px; font-size: 12px;"
                )
                ui.label(f"{len(current_story().scenes):02d} SCENES").classes("badge-soft").style(
                    "background-color: #EFEAF8; color: #523B8C; letter-spacing: 0.05em;"
                )

            with ui.row().classes("items-center gap-2"):
                if current_story().chapters:
                    ch_options = {i: c.title for i, c in enumerate(current_story().chapters)}
                    ui.select(
                        options=ch_options,
                        value=state["chapter_idx"],
                        on_change=lambda e: (
                            state.update({"chapter_idx": e.value}),
                            render_all.refresh(),
                            render_ai_drawer_body.refresh(),
                        ),
                    ).props("outlined dense").style("min-width: 210px; background-color: #FFFFFF;")

                ui.button(
                    "+ New Chapter",
                    on_click=lambda: open_add_chapter_dialog(),
                ).props("outlined no-caps").style(
                    "color: #1F1D24; border-color: #DFDAD3; background-color: #FFFFFF; "
                    "border-radius: 9px; font-weight: 500; padding: 6px 14px;"
                )
                if ch is not None:
                    ui.button(
                        icon="edit",
                        on_click=lambda: open_rename_chapter_dialog(),
                    ).props("flat round dense size=xs").style("color: #6B6575;")
                    ui.button(
                        icon="delete_outline",
                        on_click=lambda: open_delete_chapter_dialog(),
                    ).props("flat round dense size=xs").style("color: #A63A3A;")

                ui.button(
                    "AI Assistant",
                    icon="auto_awesome",
                    on_click=lambda: (ai_drawer.toggle(), render_ai_drawer_body.refresh()),
                ).props("unelevated no-caps").style(
                    "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; "
                    "font-weight: 500; padding: 6px 14px;"
                )

        # Two-Column Workspace
        with ui.row().classes("w-full no-wrap px-6 py-5 gap-5 items-start"):
            # LEFT SIDEBAR: Outliner + Emotional Valence Arc
            with ui.column().style("width: 310px; min-width: 290px; gap: 18px;"):
                # Non-Linear Scene Outliner Card
                with ui.column().classes("w-full editorial-card q-pa-md"):
                    with ui.row().classes("items-center gap-2"):
                        ui.icon("format_list_bulleted").style("color: #6B6575; font-size: 17px;")
                        ui.label("Non-Linear Scene Outliner").style(
                            "font-size: 14.5px; font-weight: 600; color: #1F1D24;"
                        )
                    ui.label(ch.title.replace("·", "/") if ch else "No active chapter").style(
                        "font-size: 12px; color: #7D7887; margin-bottom: 10px;"
                    )

                    if ch and ch.scene_ids:
                        with ui.column().classes("w-full gap-2"):
                            for idx, sid in enumerate(list(ch.scene_ids)):
                                scene_item = current_story().scenes.get(sid)
                                if not scene_item:
                                    continue
                                is_selected = sc is not None and sc.id == sid
                                row_cls = "w-full scene-row px-3 py-2 " + (
                                    "scene-row-active" if is_selected else ""
                                )
                                with ui.row().classes(row_cls + " items-center justify-between no-wrap").on(
                                    "click",
                                    lambda _e, s_id=sid: (
                                        state.update({"selected_scene_id": s_id, "active_tab": "scene"}),
                                        render_all.refresh(),
                                        render_ai_drawer_body.refresh(),
                                    ),
                                ):
                                    with ui.row().classes("items-center gap-2 no-wrap").style("min-width: 0;"):
                                        num_bg = "#E7E0F6" if is_selected else "#F3F1ED"
                                        num_fg = "#523B8C" if is_selected else "#6B6575"
                                        ui.label(f"{idx + 1:02d}").style(
                                            f"font-size: 11px; font-weight: 700; padding: 3px 6px; "
                                            f"border-radius: 6px; background-color: {num_bg}; color: {num_fg};"
                                        )
                                        with ui.column().style("gap: 3px; min-width: 0;"):
                                            ui.label(scene_item.title or "(Untitled)").classes("ellipsis").style(
                                                "font-size: 13px; font-weight: 600; color: #1F1D24; max-width: 165px;"
                                            )
                                            with ui.row().classes("items-center gap-1 no-wrap"):
                                                if scene_item.mood:
                                                    ui.label(scene_item.mood).style(
                                                        "font-size: 10.5px; color: #6B6575; "
                                                        "background-color: #F4F2EE; padding: 1px 6px; border-radius: 4px;"
                                                    )
                                                ui.label(f"{scene_item.emotional_valence:+.2f}").style(
                                                    "font-size: 10.5px; font-weight: 600; color: #523B8C;"
                                                )
                                                ui.label(scene_item.status.value).style(
                                                    f"font-size: 9.5px; font-weight: 700; padding: 1px 6px; "
                                                    f"border-radius: 4px; {_status_badge_style(scene_item.status)}"
                                                )

                                    # Up / Down reorder arrows
                                    with ui.column().style(
                                        "gap: 0px; border: 1px solid #ECE8E2; border-radius: 6px; background: #FAF9F7;"
                                    ):
                                        up_btn = ui.button(
                                            icon="keyboard_arrow_up",
                                            on_click=lambda _e, i=idx, c=ch: move_scene(c, i, i - 1),
                                        ).props("flat dense size=xs").style("min-height: 16px; padding: 0 2px;")
                                        if idx == 0:
                                            up_btn.disable()

                                        dn_btn = ui.button(
                                            icon="keyboard_arrow_down",
                                            on_click=lambda _e, i=idx, c=ch: move_scene(c, i, i + 1),
                                        ).props("flat dense size=xs").style("min-height: 16px; padding: 0 2px;")
                                        if idx == len(ch.scene_ids) - 1:
                                            dn_btn.disable()

                    else:
                        ui.label("No scenes in this chapter yet.").style("font-size: 12.5px; color: #8A8494;")

                    ui.label("⌃ ⌄  Use arrows to change scene order.").style(
                        "font-size: 11px; color: #8A8494; margin-top: 10px;"
                    )

                # Emotional Valence Arc Card
                with ui.column().classes("w-full editorial-card q-pa-md"):
                    with ui.row().classes("items-center gap-2"):
                        ui.icon("show_chart").style("color: #6B6575; font-size: 17px;")
                        ui.label("Emotional Valence Arc").style(
                            "font-size: 14.5px; font-weight: 600; color: #1F1D24;"
                        )
                    ui.label("Emotional tone across scene order").style(
                        "font-size: 12px; color: #7D7887; margin-bottom: 6px;"
                    )

                    vals = (
                        ch.emotional_arc(current_story().scenes)
                        if ch
                        else [s.emotional_valence for s in current_story().scenes.values()]
                    )
                    active_pos = (
                        ch.scene_ids.index(sc.id)
                        if (ch and sc and sc.id in ch.scene_ids)
                        else -1
                    )

                    x_labels = [f"{i + 1:02d}" for i in range(len(vals))]
                    series_data = [
                        {
                            "value": v,
                            "symbolSize": 9 if i == active_pos else 6,
                            "itemStyle": {
                                "color": "#523B8C" if i == active_pos else "#FFFFFF",
                                "borderColor": "#523B8C",
                                "borderWidth": 2,
                            },
                        }
                        for i, v in enumerate(vals)
                    ]
                    ui.echart(
                        {
                            "animation": False,
                            "grid": {"left": 32, "right": 12, "top": 12, "bottom": 22},
                            "xAxis": {
                                "type": "category",
                                "data": x_labels,
                                "axisLine": {"show": False},
                                "axisTick": {"show": False},
                                "axisLabel": {"color": "#5C5866", "fontSize": 11},
                            },
                            "yAxis": {
                                "type": "value",
                                "min": -1.0,
                                "max": 1.0,
                                "interval": 1.0,
                                "splitLine": {"lineStyle": {"color": "#ECE8E2", "type": "dashed"}},
                                "axisLabel": {"color": "#8A8494", "fontSize": 10},
                            },
                            "series": [
                                {
                                    "type": "line",
                                    "data": series_data,
                                    "lineStyle": {"color": "#523B8C", "width": 2},
                                    "areaStyle": {"color": "rgba(110, 82, 181, 0.12)"},
                                }
                            ],
                        }
                    ).style("height: 155px; width: 100%;")

                    if sc:
                        ch_num, sc_num = scene_origin(sc)
                        ch_txt = f"Ch {ch_num:02d} / " if ch_num > 0 else ""
                        ui.html(
                            f'<span style="font-size:11.5px; color:#523B8C; font-weight:600;">● Active scene</span> '
                            f'<span style="font-size:11.5px; color:#7D7887;">· {ch_txt}Scene {sc_num:02d} '
                            f'({sc.emotional_valence:+.2f})</span>'
                        )

            # RIGHT WORKSPACE PANEL
            with ui.column().classes("col editorial-card q-pa-lg").style("min-width: 0;"):
                # Pill Navigation Tabs
                with ui.row().classes("w-full items-center gap-2 pb-4 mb-4").style(
                    "border-bottom: 1px solid #ECE8E2;"
                ):
                    tab_defs = [
                        ("scene", "description", "Scene & Protagonist"),
                        ("characters", "group", "Characters"),
                        ("locations", "place", "Locations"),
                        ("topics", "book", "Blank / Topic Cards"),
                    ]
                    for key, icon_name, label in tab_defs:
                        is_active = state["active_tab"] == key
                        cls = "pill-tab row items-center gap-2 " + ("pill-tab-active" if is_active else "")
                        with ui.row().classes(cls).on(
                            "click",
                            lambda _e, k=key: (state.update({"active_tab": k}), render_all.refresh()),
                        ):
                            ui.icon(icon_name).style("font-size: 16px;")
                            ui.label(label)

                if state["active_tab"] == "scene":
                    render_scene_panel(sc, ch)
                elif state["active_tab"] == "characters":
                    render_characters_panel()
                elif state["active_tab"] == "locations":
                    render_locations_panel()
                elif state["active_tab"] == "topics":
                    render_topics_panel()

    def move_scene(chapter: Chapter, idx_a: int, idx_b: int) -> None:
        try:
            new_order = list(chapter.scene_ids)
            new_order[idx_a], new_order[idx_b] = new_order[idx_b], new_order[idx_a]
            service.reorder_chapter_scenes(current_story(), chapter.id, new_order)
            notify_ok("Scene order updated and saved.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    # TAB 1: SCENE & PROTAGONIST (Screenshot 4)
    def render_scene_panel(sc: SceneCard | None, ch: Chapter | None) -> None:
        if not sc:
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("No scene selected yet.").style("color: #7D7887;")
                ui.button(
                    "+ Add Scene",
                    on_click=lambda: create_scene(ch),
                ).props("unelevated no-caps").style("background-color: #523B8C; color: #FFFFFF; border-radius: 9px;")
            return

        ch_num, sc_num = scene_origin(sc)
        origin_str = f"CH {ch_num:02d}  /  SCENE {sc_num:02d}" if ch_num > 0 else f"SCENE {sc_num:02d}"

        # Scene Header
        with ui.row().classes("w-full items-start justify-between q-mb-md"):
            with ui.column().style("gap: 2px;"):
                ui.label(f"ACTIVE SCENE  ·  {origin_str}").classes("section-kicker")
                ui.label(sc.title or "Untitled Scene").classes("font-serif-editorial").style(
                    "font-size: 30px; font-weight: 500; color: #1F1D24; line-height: 1.15;"
                )
            with ui.row().classes("items-center gap-2"):
                ui.label(sc.status.value).classes("badge-soft").style(_status_badge_style(sc.status))
                ui.button(
                    "+ Add Scene",
                    on_click=lambda: create_scene(ch),
                ).props("outlined dense no-caps").style(
                    "color: #523B8C; border-color: #D7CEEA; border-radius: 8px; padding: 4px 10px;"
                )

        is_locked = sc.status == SceneStatus.LOCKED
        ro_prop = " readonly" if is_locked else ""

        # Row 1: Scene Title / Mood / Emotional Valence
        with ui.row().classes("w-full gap-4 q-mb-md items-start"):
            with ui.column().classes("col-6"):
                ui.label("Scene title").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                title_in = ui.input(value=sc.title).props(f"outlined dense{ro_prop}").classes("w-full")

            with ui.column().classes("col"):
                ui.label("Mood").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                mood_in = ui.input(value=sc.mood, placeholder="e.g. Wary, Angry").props(f"outlined dense{ro_prop}").classes("w-full")

            with ui.column().classes("col-3"):
                with ui.row().classes("w-full items-center justify-between"):
                    ui.label("Emotional valence").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                    ui.label("-1 to +1").style("font-size: 10.5px; color: #8A8494;")
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    val_slider = ui.slider(min=-1.0, max=1.0, step=0.05, value=sc.emotional_valence).props(
                        "color=deep-purple-8"
                    ).classes("col")
                    val_num = ui.number(
                        value=sc.emotional_valence,
                        min=-1.0,
                        max=1.0,
                        step=0.05,
                        format="%.2f",
                    ).props(f"outlined dense{ro_prop}").style("width: 78px;")
                    val_slider.bind_value(val_num, "value")
                    if is_locked:
                        val_slider.disable()

        # Row 2: Linked Characters & Location
        char_options = {cid: c.name for cid, c in current_story().characters.items()}
        loc_options = {lid: l.name for lid, l in current_story().locations.items()}

        with ui.row().classes("w-full gap-4 q-mb-md"):
            with ui.column().classes("col"):
                ui.label("Linked characters").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                chars_sel = ui.select(
                    options=char_options,
                    multiple=True,
                    value=[cid for cid in sc.character_ids if cid in char_options],
                ).props("outlined dense use-chips").classes("w-full")
                if is_locked:
                    chars_sel.disable()

            with ui.column().classes("col"):
                ui.label("Location").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                loc_sel = ui.select(
                    options=loc_options,
                    value=sc.location_id if sc.location_id in loc_options else None,
                    clearable=not is_locked,
                ).props("outlined dense").classes("w-full")
                if is_locked:
                    loc_sel.disable()

        # Row 3: Protagonist Interaction Summary
        with ui.column().classes("w-full q-mb-md"):
            ui.label("Protagonist interaction summary").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
            summary_in = ui.input(value=sc.summary).props(f"outlined dense{ro_prop}").classes("w-full")

        # Row 4: Scene Prose Editor Box
        word_count = len(sc.prose_text.split()) if sc.prose_text.strip() else 0
        with ui.column().classes("w-full q-mb-md"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Scene prose").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                ui.label(f"{word_count} words").style("font-size: 11.5px; color: #8A8494;")

            with ui.column().classes("w-full").style(
                "border: 1px solid #E2DDD7; border-radius: 10px; background-color: #FFFFFF; overflow: hidden;"
            ):
                with ui.row().classes("w-full items-center justify-between px-3 py-1").style(
                    "border-bottom: 1px solid #EFECE7; background-color: #FAF9F7;"
                ):
                    with ui.row().classes("items-center gap-3"):
                        ui.label("B").style("font-weight: 700; font-size: 12px; color: #6B6575;")
                        ui.label("I").style("font-style: italic; font-family: serif; font-size: 13px; color: #6B6575;")
                        ui.icon("format_align_left").style("font-size: 15px; color: #6B6575;")
                        ui.icon("format_quote").style("font-size: 15px; color: #6B6575;")
                    ui.label("Manuscript (Locked)" if is_locked else "Manuscript").style("font-size: 11.5px; color: #8A8494;")

                prose_in = ui.textarea(value=sc.prose_text, placeholder="Write scene prose or draft with AI Assistant...").props(
                    f"borderless autogrow rows=5{ro_prop}"
                ).classes("w-full px-3 py-2 font-serif-editorial").style("font-size: 15px; line-height: 1.65;")

        # Scene Lifecycle Footer Bar
        with ui.row().classes("w-full items-center justify-between pt-3").style(
            "border-top: 1px solid #ECE8E2;"
        ):
            with ui.column().style("gap: 2px;"):
                ui.label("Scene lifecycle").style("font-size: 13px; font-weight: 600; color: #1F1D24;")
                ui.label("Save changes, mark revised, or lock prose against overwrites.").style(
                    "font-size: 11.5px; color: #7D7887;"
                )

            with ui.row().classes("items-center gap-2"):
                ui.button(
                    "Save Scene",
                    icon="save",
                    on_click=lambda: save_scene_edits(
                        sc,
                        title_in.value,
                        mood_in.value,
                        val_num.value,
                        chars_sel.value,
                        loc_sel.value,
                        summary_in.value,
                        prose_in.value,
                    ),
                ).props("unelevated no-caps").style(
                    "background-color: #523B8C; color: #FFFFFF; border-radius: 8px; font-weight: 500; padding: 6px 14px;"
                )

                ui.button(
                    "✓ Mark Revised",
                    on_click=lambda: run_scene_action(sc, "revised"),
                ).props("unelevated no-caps").style(
                    "background-color: #EFEAF8; color: #4D3589; border-radius: 8px; font-weight: 600; padding: 6px 12px;"
                )

                ui.button(
                    "Lock Scene",
                    icon="lock",
                    on_click=lambda: run_scene_action(sc, "lock"),
                ).props("outlined no-caps").style(
                    "color: #2D2A33; border-color: #DFDAD3; border-radius: 8px; font-weight: 500; padding: 6px 12px;"
                )

                ui.button(
                    "Unlock",
                    icon="lock_open",
                    on_click=lambda: run_scene_action(sc, "unlock"),
                ).props("outlined no-caps").style(
                    "color: #6B6575; border-color: #DFDAD3; border-radius: 8px; font-weight: 500; padding: 6px 12px;"
                )

                ui.button(
                    "Delete Scene",
                    icon="delete_outline",
                    on_click=lambda s_id=sc.id: delete_card(s_id),
                ).props("outlined no-caps").style(
                    "color: #A63A3A; border-color: #E8CACA; border-radius: 8px; font-weight: 500; padding: 6px 12px;"
                )

        if state["warning_banner"]:
            with ui.row().classes("w-full items-center justify-between px-3 py-2 q-mt-md").style(
                "background-color: #FBF6EC; border: 1px solid #EBD9B5; border-radius: 8px;"
            ):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("warning_amber").style("color: #9A6B16; font-size: 16px;")
                    ui.label(str(state["warning_banner"])).style("font-size: 12px; color: #7C5510;")
                ui.button(
                    icon="close",
                    on_click=lambda: (state.update({"warning_banner": ""}), render_all.refresh()),
                ).props("flat round dense size=xs").style("color: #7C5510;")

    def create_scene(ch: Chapter | None) -> None:
        try:
            new_scene = SceneCard(title="New Scene", mood="Neutral", emotional_valence=0.0)
            current_story().add_card(new_scene)
            if ch is not None:
                ch.scene_ids.append(new_scene.id)
            repo.save_story(current_story())
            state["selected_scene_id"] = new_scene.id
            notify_ok("Scene created.")
            render_all.refresh()
            render_ai_drawer_body.refresh()
        except DomainError as exc:
            notify_error(exc)
            render_all.refresh()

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
            sc.update_details(
                title=title or "",
                mood=mood or "",
                valence=0.0 if valence is None else float(valence),
                character_ids=list(char_ids or []),
                location_id=loc_id,
                summary=summary or "",
                prose=prose,
            )
            repo.save_story(current_story())
            notify_ok("Scene saved.")
            render_all.refresh()
            render_ai_drawer_body.refresh()
        except DomainError as exc:
            notify_error(exc)
            render_all.refresh()

    def run_scene_action(sc: SceneCard, action: str) -> None:
        try:
            if action == "revised":
                sc.mark_revised()
            elif action == "lock":
                sc.lock()
            elif action == "unlock":
                sc.unlock()
            repo.save_story(current_story())
            notify_ok(f"Scene status updated to {sc.status.value}.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)
            render_all.refresh()

    # TAB 2: CHARACTERS DIRECTORY (Screenshot 3)
    def render_characters_panel() -> None:
        with ui.row().classes("w-full items-start justify-between q-mb-md"):
            with ui.column().style("gap: 2px;"):
                ui.label("CAST").classes("section-kicker")
                ui.label("Characters").classes("font-serif-editorial").style(
                    "font-size: 30px; font-weight: 500; color: #1F1D24;"
                )
                ui.label("Keep track of who appears in the story and where they belong.").style(
                    "font-size: 13px; color: #7D7887;"
                )
            ui.button(
                "+ Add Character",
                on_click=lambda: open_add_char_dialog(),
            ).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; font-weight: 600; padding: 8px 16px;"
            )

        with ui.row().classes("w-full items-center justify-between q-mb-sm"):
            ui.label("CAST DIRECTORY").classes("section-kicker")
            ui.label(f"{len(current_story().characters)} characters").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for idx, c in enumerate(current_story().characters.values()):
                role_label = "Protagonist" if idx == 0 else "Supporting"
                with ui.column().classes("sub-card q-pa-md justify-between"):
                    with ui.column().classes("w-full").style("gap: 10px;"):
                        with ui.row().classes("w-full items-center justify-between"):
                            with ui.row().classes("items-center gap-2"):
                                ui.icon("group").style("color: #6B6575; font-size: 18px;")
                                ui.label(c.name).classes("font-serif-editorial").style(
                                    "font-size: 19px; font-weight: 500; color: #1F1D24;"
                                )
                            with ui.row().classes("items-center gap-1"):
                                ui.label(role_label).classes("badge-soft").style(
                                    "background-color: #EFEAF8; color: #523B8C;"
                                )
                                ui.button(
                                    icon="edit",
                                    on_click=lambda _e, cid=c.id: open_edit_char_dialog(cid),
                                ).props("flat round dense size=xs").style("color: #6B6575;")
                                ui.button(
                                    icon="delete_outline",
                                    on_click=lambda _e, cid=c.id: delete_card(cid),
                                ).props("flat round dense size=sm").style("color: #8A8494;")

                        with ui.column().style("gap: 2px;"):
                            ui.label("Background").style("font-size: 11.5px; font-weight: 600; color: #2D2A33;")
                            ui.label(c.background or "No background recorded.").style(
                                "font-size: 12.5px; color: #5C5866; line-height: 1.45;"
                            )

                        with ui.column().style("gap: 2px;"):
                            ui.label("Personality").style("font-size: 11.5px; font-weight: 600; color: #2D2A33;")
                            ui.label(c.personality or "No personality notes.").style(
                                "font-size: 12.5px; color: #5C5866; line-height: 1.45;"
                            )

                        with ui.column().style("gap: 4px;"):
                            ui.label("Linked locations").style("font-size: 11.5px; font-weight: 600; color: #2D2A33;")
                            with ui.row().classes("gap-2 wrap"):
                                linked = [current_story().locations[lid] for lid in c.location_ids if lid in current_story().locations]
                                if linked:
                                    for loc in linked:
                                        with ui.row().classes("items-center gap-1 px-2 py-1").style(
                                            "background-color: #EFEAF8; border-radius: 6px;"
                                        ):
                                            ui.icon("place").style("font-size: 13px; color: #523B8C;")
                                            ui.label(loc.name).style(
                                                "font-size: 11.5px; font-weight: 500; color: #4D3589;"
                                            )
                                else:
                                    ui.label("None").style("font-size: 12px; color: #8A8494;")

    # TAB 3: LOCATIONS DIRECTORY (Screenshot 2)
    def render_locations_panel() -> None:
        with ui.row().classes("w-full items-start justify-between q-mb-md"):
            with ui.column().style("gap: 2px;"):
                ui.label("SETTING").classes("section-kicker")
                ui.label("Locations").classes("font-serif-editorial").style(
                    "font-size: 30px; font-weight: 500; color: #1F1D24;"
                )
                ui.label("Collect the places that shape the story, from their mood to the smallest sensory detail.").style(
                    "font-size: 13px; color: #7D7887;"
                )
            ui.button(
                "+ Add Location",
                on_click=lambda: open_add_loc_dialog(),
            ).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; font-weight: 600; padding: 8px 16px;"
            )

        with ui.row().classes("w-full items-center justify-between q-mb-sm"):
            ui.label("LOCATION DIRECTORY").classes("section-kicker")
            ui.label(f"{len(current_story().locations)} locations").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for idx, loc in enumerate(current_story().locations.values()):
                tag_label = "Exterior" if idx % 2 == 0 else "Interior"
                with ui.column().classes("sub-card q-pa-md").style("gap: 10px;"):
                    with ui.row().classes("w-full items-center justify-between"):
                        with ui.row().classes("items-center gap-2"):
                            ui.icon("place").style("color: #6B6575; font-size: 18px;")
                            ui.label(loc.name).classes("font-serif-editorial").style(
                                "font-size: 19px; font-weight: 500; color: #1F1D24;"
                            )
                        with ui.row().classes("items-center gap-1"):
                            ui.label(tag_label).classes("badge-soft").style(
                                "background-color: #EFEAF8; color: #523B8C;"
                            )
                            ui.button(
                                icon="edit",
                                on_click=lambda _e, l_id=loc.id: open_edit_loc_dialog(l_id),
                            ).props("flat round dense size=xs").style("color: #6B6575;")
                            ui.button(
                                icon="delete_outline",
                                on_click=lambda _e, lid=loc.id: delete_card(lid),
                            ).props("flat round dense size=sm").style("color: #8A8494;")

                    with ui.column().style("gap: 2px;"):
                        ui.label("Atmosphere").style("font-size: 11.5px; font-weight: 600; color: #2D2A33;")
                        ui.label(loc.atmosphere or "No atmosphere notes.").style(
                            "font-size: 12.5px; color: #5C5866; line-height: 1.45;"
                        )

                    with ui.column().style("gap: 2px;"):
                        ui.label("Sensory details").style("font-size: 11.5px; font-weight: 600; color: #2D2A33;")
                        ui.label(loc.sensory_details or "No sensory details recorded.").style(
                            "font-size: 12.5px; color: #5C5866; line-height: 1.45;"
                        )

    # TAB 4: BLANK / TOPIC CARDS (Screenshot 1)
    def render_topics_panel() -> None:
        with ui.row().classes("w-full items-start justify-between q-mb-md"):
            with ui.column().style("gap: 2px;"):
                ui.label("NOTEBOOK").classes("section-kicker")
                ui.label("Blank / Topic Cards").classes("font-serif-editorial").style(
                    "font-size: 30px; font-weight: 500; color: #1F1D24;"
                )
                ui.label("Name your own topics and keep worldbuilding notes outside the scene order.").style(
                    "font-size: 13px; color: #7D7887;"
                )
            ui.button(
                "+ Add Blank Topic Card",
                on_click=add_blank_topic,
            ).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; font-weight: 600; padding: 8px 16px;"
            )

        with ui.row().classes("w-full items-center justify-between q-mb-sm"):
            ui.label("TOPIC NOTEBOOK").classes("section-kicker")
            ui.label(f"{len(current_story().topics)} cards").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for t in current_story().topics.values():
                is_untitled = not t.title.strip()
                card_style = "border-style: dashed; background-color: #FCFBFA;" if is_untitled else ""
                with ui.column().classes("sub-card q-pa-md").style(f"gap: 8px; {card_style}"):
                    with ui.row().classes("w-full items-center justify-between"):
                        with ui.row().classes("items-center gap-2"):
                            ui.icon("book").style("color: #6B6575; font-size: 17px;")
                            display_title = t.title if t.title.strip() else "Untitled topic"
                            title_color = "#8A8494" if is_untitled else "#1F1D24"
                            ui.label(display_title).classes("font-serif-editorial").style(
                                f"font-size: 18px; font-weight: 500; color: {title_color};"
                            )
                        with ui.row().classes("items-center gap-1"):
                            ui.button(
                                icon="edit",
                                on_click=lambda _e, card=t: open_edit_topic_dialog(card),
                            ).props("flat round dense size=sm").style("color: #6B6575;")
                            ui.button(
                                icon="delete_outline",
                                on_click=lambda _e, tid=t.id: delete_card(tid),
                            ).props("flat round dense size=sm").style("color: #8A8494;")

                    ui.label(t.notes if t.notes.strip() else "Write a note...").style(
                        f"font-size: 12.5px; color: {'#9A94A3' if not t.notes.strip() else '#5C5866'}; line-height: 1.5;"
                    )

    def add_blank_topic() -> None:
        try:
            t = TopicCard()
            current_story().add_card(t)
            repo.save_story(current_story())
            notify_ok("Blank topic card added.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def _card_label(st: Story, card_id: str) -> tuple[str, str]:
        if card_id in st.scenes:
            return ("Scene", st.scenes[card_id].title or "Untitled Scene")
        if card_id in st.characters:
            return ("Character", st.characters[card_id].name or "Unnamed Character")
        if card_id in st.locations:
            return ("Location", st.locations[card_id].name or "Unnamed Location")
        if card_id in st.topics:
            return ("Topic Card", st.topics[card_id].title or "Untitled Topic")
        return ("Card", card_id)

    def delete_card(card_id: str) -> None:
        st = current_story()
        if st is None:
            return
        kind, label = _card_label(st, card_id)

        with ui.dialog() as dlg, ui.card().classes("editorial-card q-pa-md").style("min-width: 370px;"):
            ui.label(f"Delete {kind}").classes("font-serif-editorial").style(
                "font-size: 20px; font-weight: 500; color: #1F1D24;"
            )
            ui.label(
                f"Are you sure you want to delete '{label}'?"
            ).style("font-size: 13px; color: #5C5866; line-height: 1.5; margin: 6px 0 14px 0;")

            def confirm_card_delete() -> None:
                dlg.close()
                try:
                    st.delete_card(card_id)
                    if state["selected_scene_id"] == card_id:
                        ch = active_chapter()
                        state["selected_scene_id"] = (
                            ch.scene_ids[0]
                            if ch and ch.scene_ids
                            else next(iter(st.scenes.keys()), None)
                        )
                    repo.save_story(st)
                    notify_ok(f"{kind} removed.")
                    render_all.refresh()
                    render_ai_drawer_body.refresh()
                except DomainError as exc:
                    notify_error(exc)

            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Cancel", on_click=dlg.close).props("flat no-caps")
                ui.button("Delete", on_click=confirm_card_delete).props("unelevated no-caps").style(
                    "background-color: #A63A3A; color: #FFFFFF; border-radius: 8px; font-weight: 600;"
                )

        dlg.open()
    # DIALOGS
    with ui.dialog() as add_chapter_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 340px;"):
        ui.label("Create New Chapter").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        ch_in = ui.input("Chapter Title", value="Chapter 02").props("outlined dense").classes("w-full")

        def submit_chapter() -> None:
            st = current_story()
            if st is None:
                return
            title = (ch_in.value or "").strip() or f"Chapter {len(st.chapters) + 1:02d}"
            st.chapters.append(Chapter(title=title))
            state["chapter_idx"] = len(st.chapters) - 1
            repo.save_story(st)
            add_chapter_dialog.close()
            notify_ok(f"Added {title}.")
            render_all.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=add_chapter_dialog.close).props("flat no-caps")
            ui.button("Create", on_click=submit_chapter).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_add_chapter_dialog() -> None:
        st = current_story()
        next_num = (len(st.chapters) if st else 0) + 1
        ch_in.value = f"Chapter {next_num:02d}"
        add_chapter_dialog.open()

    def open_edit_topic_dialog(card: TopicCard) -> None:
        with ui.dialog() as dlg, ui.card().classes("editorial-card q-pa-md").style("min-width: 420px;"):
            ui.label("Edit Topic Card").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
            t_title = ui.input("Topic Title (e.g. History, Language, Geography)", value=card.title).props("outlined dense").classes("w-full")
            t_cat = ui.input("Category", value=card.category).props("outlined dense").classes("w-full")
            t_notes = ui.textarea("Notes", value=card.notes).props("outlined dense rows=4").classes("w-full")

            def save_t() -> None:
                try:
                    card.rename(t_title.value or "", t_cat.value or "")
                    card.notes = t_notes.value or ""
                    repo.save_story(current_story())
                    dlg.close()
                    notify_ok("Topic card saved.")
                    render_all.refresh()
                except DomainError as exc:
                    notify_error(exc)

            with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
                ui.button("Cancel", on_click=dlg.close).props("flat no-caps")
                ui.button("Save Topic", on_click=save_t).props("unelevated no-caps").style(
                    "background-color: #523B8C; color: #FFFFFF;"
                )
        dlg.open()

    def switch_story(story_id: str) -> None:
        if story_id not in stories_by_id:
            return
        st = stories_by_id[story_id]
        story_holder["current"] = st
        state["chapter_idx"] = 0 if st.chapters else -1
        state["selected_scene_id"] = (
            st.chapters[0].scene_ids[0]
            if st.chapters and st.chapters[0].scene_ids
            else next(iter(st.scenes.keys()), None)
        )
        state["warning_banner"] = ""
        render_all.refresh()
        render_ai_drawer_body.refresh()

    def open_rename_story_dialog() -> None:
        st = current_story()
        with ui.dialog() as dlg, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
            ui.label("Rename Story").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
            s_title = ui.input("Story Title", value=st.title).props("outlined dense").classes("w-full")
            s_bg = ui.textarea("Story Background / Premise", value=st.background).props("outlined dense rows=3").classes("w-full")

            def save_story_meta() -> None:
                clean_title = (s_title.value or "").strip()
                if not clean_title:
                    notify_error(DomainError("Story title cannot be empty."))
                    return
                st.title = clean_title
                st.background = s_bg.value or ""
                repo.save_story(st)
                stories_by_id[st.id] = st
                dlg.close()
                notify_ok("Story updated.")
                render_all.refresh()

            with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
                ui.button("Cancel", on_click=dlg.close).props("flat no-caps")
                ui.button("Save", on_click=save_story_meta).props("unelevated no-caps").style(
                    "background-color: #523B8C; color: #FFFFFF;"
                )
        dlg.open()

    with ui.dialog() as delete_story_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 380px;"):
        ui.label("Delete Story").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500; color: #1F1D24;")
        del_story_msg = ui.label("").style("font-size: 13px; color: #5C5866; line-height: 1.5; margin: 6px 0 12px 0;")

        def confirm_delete_story() -> None:
            st = current_story()
            delete_story_dialog.close()
            if st is None:
                return
            deleted_title = st.title
            repo.delete_story(st.id)
            stories_by_id.pop(st.id, None)
            if stories_by_id:
                next_id = next(iter(stories_by_id.keys()))
                switch_story(next_id)
            else:
                story_holder["current"] = None
                state["chapter_idx"] = -1
                state["selected_scene_id"] = None
                state["warning_banner"] = ""
                render_all.refresh()
                render_ai_drawer_body.refresh()
            notify_ok(f"Deleted story '{deleted_title}'.")

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=delete_story_dialog.close).props("flat no-caps")
            ui.button("Delete Story", on_click=confirm_delete_story).props("unelevated no-caps").style(
                "background-color: #A63A3A; color: #FFFFFF; border-radius: 8px; font-weight: 600;"
            )

    def open_delete_story_dialog() -> None:
        st = current_story()
        if st is None:
            return
        del_story_msg.set_text(
            f"Are you sure you want to permanently delete '{st.title}' and all its chapters, scenes, and cards?"
        )
        delete_story_dialog.open()

    with ui.dialog() as new_story_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
        ui.label("Create New Story").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        ns_title = ui.input("Story Title", placeholder="e.g. The Glass Observatory").props("outlined dense").classes("w-full")
        ns_bg = ui.textarea("Background / World Premise", placeholder="Optional world notes...").props("outlined dense rows=3").classes("w-full")

        def submit_new_story() -> None:
            clean_title = (ns_title.value or "").strip()
            if not clean_title:
                notify_error(DomainError("Story title cannot be empty."))
                return
            created = Story(title=clean_title, background=ns_bg.value or "")
            created.chapters.append(Chapter(title="Chapter 01"))
            created.add_card(TopicCard(title="", category="Notebook"))
            repo.save_story(created)
            stories_by_id[created.id] = created
            ns_title.set_value("")
            ns_bg.set_value("")
            ns_title.update()
            ns_bg.update()
            new_story_dialog.close()
            switch_story(created.id)
            notify_ok(f"Created story '{created.title}'.")

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=new_story_dialog.close).props("flat no-caps")
            ui.button("Create Story", on_click=submit_new_story).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    with ui.dialog() as rename_chapter_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 360px;"):
        ui.label("Rename Chapter").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        rename_ch_in = ui.input("Chapter Title").props("outlined dense").classes("w-full")

        def submit_rename_chapter() -> None:
            st = current_story()
            ch = active_chapter()
            if st is None or ch is None:
                return
            clean_title = (rename_ch_in.value or "").strip()
            if not clean_title:
                notify_error(DomainError("Chapter title cannot be empty."))
                return
            ch.title = clean_title
            repo.save_story(st)
            rename_chapter_dialog.close()
            notify_ok("Chapter renamed.")
            render_all.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=rename_chapter_dialog.close).props("flat no-caps")
            ui.button("Save", on_click=submit_rename_chapter).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_rename_chapter_dialog() -> None:
        ch = active_chapter()
        if ch is None:
            return
        rename_ch_in.set_value(ch.title)
        rename_ch_in.update()
        rename_chapter_dialog.open()

    with ui.dialog() as delete_chapter_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 380px;"):
        ui.label("Delete Chapter").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500; color: #1F1D24;")
        del_ch_msg = ui.label("").style("font-size: 13px; color: #5C5866; line-height: 1.5; margin: 6px 0 14px 0;")

        def confirm_delete_chapter() -> None:
            st = current_story()
            ch = active_chapter()
            delete_chapter_dialog.close()
            if st is None or ch is None:
                return
            deleted_title = ch.title
            try:
                st.delete_chapter(ch.id)
                if st.chapters:
                    new_idx = min(int(state["chapter_idx"]), len(st.chapters) - 1)  # type: ignore[arg-type]
                    state["chapter_idx"] = max(0, new_idx)
                    next_ch = st.chapters[state["chapter_idx"]]  # type: ignore[index]
                    state["selected_scene_id"] = (
                        next_ch.scene_ids[0]
                        if next_ch.scene_ids
                        else next(iter(st.scenes.keys()), None)
                    )
                else:
                    state["chapter_idx"] = -1
                    state["selected_scene_id"] = next(iter(st.scenes.keys()), None)
                repo.save_story(st)
                notify_ok(f"Deleted '{deleted_title}'.")
                render_all.refresh()
                render_ai_drawer_body.refresh()
            except DomainError as exc:
                notify_error(exc)

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=delete_chapter_dialog.close).props("flat no-caps")
            ui.button("Delete Chapter", on_click=confirm_delete_chapter).props("unelevated no-caps").style(
                "background-color: #A63A3A; color: #FFFFFF; border-radius: 8px; font-weight: 600;"
            )

    def open_delete_chapter_dialog() -> None:
        ch = active_chapter()
        if ch is None:
            return
        n_scenes = len(ch.scene_ids)
        del_ch_msg.set_text(
            f"Are you sure you want to delete '{ch.title}' and its {n_scenes} scene(s)?"
        )
        delete_chapter_dialog.open()

    def open_new_story_dialog() -> None:
        ns_title.set_value("")
        ns_bg.set_value("")
        ns_title.update()
        ns_bg.update()
        new_story_dialog.open()

    def open_add_loc_dialog() -> None:
        for inp in (l_name_in, l_desc_in):
            inp.set_value("")
            inp.update()
        add_loc_dialog.open()

    def open_edit_char_dialog(char_id: str) -> None:
        st = current_story()
        if st is None:
            return
        real_id = char_id if char_id in st.characters else next(
            (k for k, v in st.characters.items() if getattr(v, "id", None) == char_id),
            None,
        )
        if real_id is None:
            return
        card = st.characters[real_id]
        editing_ids["char_id"] = real_id
        ec_name_in.set_value(card.name or "")
        role_val = getattr(card, "role", None) or getattr(card, "archetype", None) or getattr(card, "tag", "Protagonist")
        if role_val and role_val not in ec_role_in.options:
            ec_role_in.options = list(dict.fromkeys([*ec_role_in.options, role_val]))
        ec_role_in.set_value(role_val or "Protagonist")
        bg_val = getattr(card, "background", None)
        if bg_val is None:
            bg_val = getattr(card, "backstory", None) or getattr(card, "description", "")
        ec_bg_in.set_value(bg_val or "")
        pers_val = getattr(card, "personality", None)
        if pers_val is None:
            pers_val = getattr(card, "traits", "")
        ec_pers_in.set_value(", ".join(pers_val) if isinstance(pers_val, list) else (pers_val or ""))
        opts = _loc_options()
        ec_locs_in.options = opts
        raw_links = list(
            getattr(card, "linked_locations", None)
            or getattr(card, "location_ids", None)
            or []
        )
        ec_locs_in.set_value([lid for lid in raw_links if lid in opts])
        for el in (ec_name_in, ec_role_in, ec_bg_in, ec_pers_in, ec_locs_in):
            el.update()
        edit_char_dialog.open()

    def open_edit_loc_dialog(loc_id: str) -> None:
        st = current_story()
        if st is None or loc_id not in st.locations:
            return
        loc = st.locations[loc_id]
        editing_ids["loc_id"] = loc_id
        el_name_in.set_value(loc.name or "")
        desc_val = getattr(loc, "description", None)
        if desc_val is None:
            desc_val = getattr(loc, "notes", "")
        el_desc_in.set_value(desc_val or "")
        for inp in (el_name_in, el_desc_in):
            inp.update()
        edit_loc_dialog.open()

    editing_ids: dict[str, str] = {"char_id": "", "loc_id": ""}

    def _loc_options() -> dict[str, str]:
        st = current_story()
        return {lid: l.name for lid, l in st.locations.items()} if st else {}

    with ui.dialog() as add_char_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
        ui.label("Add Character").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        c_name_in = ui.input("Name", placeholder="e.g. Captain Maren").props("outlined dense").classes("w-full")
        c_role_in = ui.select(
            ["Protagonist", "Antagonist", "Supporting", "Minor"],
            value="Protagonist",
            label="Role",
        ).props("outlined dense").classes("w-full")
        c_bg_in = ui.textarea("Background", placeholder="Character history and origin...").props("outlined dense rows=2").classes("w-full")
        c_pers_in = ui.textarea("Personality", placeholder="Temperament, habits, voice...").props("outlined dense rows=2").classes("w-full")
        c_locs_in = ui.select({}, multiple=True, label="Linked locations").props("outlined dense use-chips").classes("w-full")

        def submit_character() -> None:
            st = current_story()
            if st is None:
                return
            name = (c_name_in.value or "").strip()
            if not name:
                notify_error(DomainError("Character name cannot be empty."))
                return
            kwargs: dict[str, object] = {"name": name}
            if None:
                kwargs[None] = c_role_in.value or "Supporting"
            if 'background':
                kwargs['background'] = c_bg_in.value or ""
            if 'personality':
                val = c_pers_in.value or ""
                kwargs['personality'] = [x.strip() for x in val.split(",") if x.strip()] if 'personality' == "traits" else val
            if 'location_ids':
                kwargs['location_ids'] = list(c_locs_in.value or [])
            st.add_card(CharacterCard(**kwargs))  # type: ignore[arg-type]
            repo.save_story(st)
            add_char_dialog.close()
            notify_ok(f"Added character '{name}'.")
            render_all.refresh()
            render_ai_drawer_body.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=add_char_dialog.close).props("flat no-caps")
            ui.button("Add Character", on_click=submit_character).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_add_char_dialog() -> None:
        c_name_in.set_value("")
        c_role_in.set_value("Protagonist")
        c_bg_in.set_value("")
        c_pers_in.set_value("")
        c_locs_in.options = _loc_options()
        c_locs_in.set_value([])
        for el in (c_name_in, c_role_in, c_bg_in, c_pers_in, c_locs_in):
            el.update()
        add_char_dialog.open()

    with ui.dialog() as edit_char_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
        ui.label("Edit Character").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        ec_name_in = ui.input("Name").props("outlined dense").classes("w-full")
        ec_role_in = ui.select(
            ["Protagonist", "Antagonist", "Supporting", "Minor"],
            value="Protagonist",
            label="Role",
        ).props("outlined dense").classes("w-full")
        ec_bg_in = ui.textarea("Background").props("outlined dense rows=2").classes("w-full")
        ec_pers_in = ui.textarea("Personality").props("outlined dense rows=2").classes("w-full")
        ec_locs_in = ui.select({}, multiple=True, label="Linked locations").props("outlined dense use-chips").classes("w-full")

        def submit_edit_character() -> None:
            st = current_story()
            cid = editing_ids["char_id"]
            if st is None or cid not in st.characters:
                edit_char_dialog.close()
                return
            name = (ec_name_in.value or "").strip()
            if not name:
                notify_error(DomainError("Character name cannot be empty."))
                return
            card = st.characters[cid]
            card.name = name
            if None:
                setattr(card, None, ec_role_in.value or "Supporting")
            if 'background':
                setattr(card, 'background', ec_bg_in.value or "")
            if 'personality':
                val = ec_pers_in.value or ""
                setattr(card, 'personality', [x.strip() for x in val.split(",") if x.strip()] if 'personality' == "traits" else val)
            if 'location_ids':
                setattr(card, 'location_ids', list(ec_locs_in.value or []))
            repo.save_story(st)
            edit_char_dialog.close()
            notify_ok(f"Updated character '{name}'.")
            render_all.refresh()
            render_ai_drawer_body.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=edit_char_dialog.close).props("flat no-caps")
            ui.button("Save", on_click=submit_edit_character).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_edit_char_dialog(char_id: str) -> None:
        st = current_story()
        if st is None or char_id not in st.characters:
            return
        card = st.characters[char_id]
        editing_ids["char_id"] = char_id
        ec_name_in.set_value(card.name or "")
        role_val = getattr(card, None, "Protagonist") if None else "Protagonist"
        if role_val not in ("Protagonist", "Antagonist", "Supporting", "Minor"):
            ec_role_in.options = list(dict.fromkeys(["Protagonist", "Antagonist", "Supporting", "Minor", role_val]))
        ec_role_in.set_value(role_val or "Protagonist")
        ec_bg_in.set_value((getattr(card, 'background', "") if 'background' else "") or "")
        pers_val = getattr(card, 'personality', "") if 'personality' else ""
        ec_pers_in.set_value(", ".join(pers_val) if isinstance(pers_val, list) else (pers_val or ""))
        opts = _loc_options()
        ec_locs_in.options = opts
        raw_links = list(getattr(card, 'location_ids', []) or []) if 'location_ids' else []
        ec_locs_in.set_value([lid for lid in raw_links if lid in opts])
        for el in (ec_name_in, ec_role_in, ec_bg_in, ec_pers_in, ec_locs_in):
            el.update()
        edit_char_dialog.open()

    with ui.dialog() as add_loc_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
        ui.label("Add Location").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        l_name_in = ui.input("Location Name", placeholder="e.g. The Salt Docks").props("outlined dense").classes("w-full")
        l_type_in = ui.select(["Exterior", "Interior", "Transition", "Other"], value="Exterior", label="Setting Type").props("outlined dense").classes("w-full")
        l_atm_in = ui.textarea("Atmosphere", placeholder="Mood, lighting, weather...").props("outlined dense rows=2").classes("w-full")
        l_sens_in = ui.textarea("Sensory details", placeholder="Sounds, smells, textures...").props("outlined dense rows=2").classes("w-full")

        def submit_location() -> None:
            st = current_story()
            if st is None:
                return
            name = (l_name_in.value or "").strip()
            if not name:
                notify_error(DomainError("Location name cannot be empty."))
                return
            kwargs: dict[str, object] = {"name": name}
            if None:
                kwargs[None] = l_type_in.value or "Exterior"
            if 'atmosphere':
                kwargs['atmosphere'] = l_atm_in.value or ""
            if 'sensory_details':
                kwargs['sensory_details'] = l_sens_in.value or ""
            st.add_card(LocationCard(**kwargs))  # type: ignore[arg-type]
            repo.save_story(st)
            add_loc_dialog.close()
            notify_ok(f"Added location '{name}'.")
            render_all.refresh()
            render_ai_drawer_body.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=add_loc_dialog.close).props("flat no-caps")
            ui.button("Add Location", on_click=submit_location).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_add_loc_dialog() -> None:
        l_name_in.set_value("")
        l_type_in.set_value("Exterior")
        l_atm_in.set_value("")
        l_sens_in.set_value("")
        for el in (l_name_in, l_type_in, l_atm_in, l_sens_in):
            el.update()
        add_loc_dialog.open()

    with ui.dialog() as edit_loc_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 400px;"):
        ui.label("Edit Location").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        el_name_in = ui.input("Location Name").props("outlined dense").classes("w-full")
        el_type_in = ui.select(["Exterior", "Interior", "Transition", "Other"], value="Exterior", label="Setting Type").props("outlined dense").classes("w-full")
        el_atm_in = ui.textarea("Atmosphere").props("outlined dense rows=2").classes("w-full")
        el_sens_in = ui.textarea("Sensory details").props("outlined dense rows=2").classes("w-full")

        def submit_edit_location() -> None:
            st = current_story()
            lid = editing_ids["loc_id"]
            if st is None or lid not in st.locations:
                edit_loc_dialog.close()
                return
            name = (el_name_in.value or "").strip()
            if not name:
                notify_error(DomainError("Location name cannot be empty."))
                return
            loc = st.locations[lid]
            loc.name = name
            if None:
                setattr(loc, None, el_type_in.value or "Exterior")
            if 'atmosphere':
                setattr(loc, 'atmosphere', el_atm_in.value or "")
            if 'sensory_details':
                setattr(loc, 'sensory_details', el_sens_in.value or "")
            repo.save_story(st)
            edit_loc_dialog.close()
            notify_ok(f"Updated location '{name}'.")
            render_all.refresh()
            render_ai_drawer_body.refresh()

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=edit_loc_dialog.close).props("flat no-caps")
            ui.button("Save", on_click=submit_edit_location).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    def open_edit_loc_dialog(loc_id: str) -> None:
        st = current_story()
        if st is None or loc_id not in st.locations:
            return
        loc = st.locations[loc_id]
        editing_ids["loc_id"] = loc_id
        el_name_in.set_value(loc.name or "")
        t_val = getattr(loc, None, "Exterior") if None else "Exterior"
        if t_val not in ("Exterior", "Interior", "Transition", "Other"):
            el_type_in.options = list(dict.fromkeys(["Exterior", "Interior", "Transition", "Other", t_val]))
        el_type_in.set_value(t_val or "Exterior")
        el_atm_in.set_value((getattr(loc, 'atmosphere', "") if 'atmosphere' else "") or "")
        el_sens_in.set_value((getattr(loc, 'sensory_details', "") if 'sensory_details' else "") or "")
        for el in (el_name_in, el_type_in, el_atm_in, el_sens_in):
            el.update()
        edit_loc_dialog.open()

    render_all()


@ui.page("/")
def index() -> None:
    create_app()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Non-Linear Story & Scene Graph Editor", reload=False)

