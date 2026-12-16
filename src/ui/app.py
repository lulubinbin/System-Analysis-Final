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
    story: Story = _init_demo_story(repo)

    state: dict[str, object] = {
        "chapter_idx": len(story.chapters) - 1 if story.chapters else -1,
        "selected_scene_id": (
            story.chapters[-1].scene_ids[1]
            if story.chapters and len(story.chapters[-1].scene_ids) > 1
            else next(iter(story.scenes.keys()), None)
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
        idx = int(state["chapter_idx"])  # type: ignore[arg-type]
        if not story.chapters or idx < 0 or idx >= len(story.chapters):
            return None
        return story.chapters[idx]

    def scene_origin(sc: SceneCard | None) -> tuple[int, int]:
        if sc is None:
            return (0, 0)
        ch = active_chapter()
        if ch and sc.id in ch.scene_ids:
            return (int(state["chapter_idx"]) + 1, ch.scene_ids.index(sc.id) + 1)
        for c_idx, chapter in enumerate(story.chapters):
            if sc.id in chapter.scene_ids:
                return (c_idx + 1, chapter.scene_ids.index(sc.id) + 1)
        all_ids = list(story.scenes.keys())
        return (0, all_ids.index(sc.id) + 1 if sc.id in all_ids else 1)

    def active_scene() -> SceneCard | None:
        sid = state["selected_scene_id"]
        if isinstance(sid, str) and sid in story.scenes:
            return story.scenes[sid]
        ch = active_chapter()
        if ch and ch.scene_ids:
            first_id = ch.scene_ids[0]
            if first_id in story.scenes:
                state["selected_scene_id"] = first_id
                return story.scenes[first_id]
        return next(iter(story.scenes.values()), None)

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
                        story.characters[cid].name for cid in sc.character_ids if cid in story.characters
                    ]
                    if sc.location_id and sc.location_id in story.locations:
                        linked_names.append(story.locations[sc.location_id].name)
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
                service.draft_scene_prose(story, sc.id)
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
                ui.label(story.title).classes("font-serif-editorial").style(
                    "font-size: 28px; font-weight: 500; color: #1F1D24; letter-spacing: -0.01em;"
                )
                ui.label(f"{len(story.scenes):02d} SCENES").classes("badge-soft").style(
                    "background-color: #EFEAF8; color: #523B8C; letter-spacing: 0.05em;"
                )

            with ui.row().classes("items-center gap-2"):
                if story.chapters:
                    ch_options = {i: c.title for i, c in enumerate(story.chapters)}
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
                    on_click=lambda: add_chapter_dialog.open(),
                ).props("outlined no-caps").style(
                    "color: #1F1D24; border-color: #DFDAD3; background-color: #FFFFFF; "
                    "border-radius: 9px; font-weight: 500; padding: 6px 14px;"
                )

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
                                scene_item = story.scenes.get(sid)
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
                        ch.emotional_arc(story.scenes)
                        if ch
                        else [s.emotional_valence for s in story.scenes.values()]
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
            service.reorder_chapter_scenes(story, chapter.id, new_order)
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

        # Row 1: Scene Title / Mood / Emotional Valence
        with ui.row().classes("w-full gap-4 q-mb-md items-start"):
            with ui.column().classes("col-6"):
                ui.label("Scene title").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                title_in = ui.input(value=sc.title).props("outlined dense").classes("w-full")

            with ui.column().classes("col"):
                ui.label("Mood").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                mood_in = ui.input(value=sc.mood, placeholder="e.g. Wary, Angry").props("outlined dense").classes("w-full")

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
                    ).props("outlined dense").style("width: 78px;")
                    val_slider.bind_value(val_num, "value")

        # Row 2: Linked Characters & Location
        char_options = {cid: c.name for cid, c in story.characters.items()}
        loc_options = {lid: l.name for lid, l in story.locations.items()}

        with ui.row().classes("w-full gap-4 q-mb-md"):
            with ui.column().classes("col"):
                ui.label("Linked characters").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                chars_sel = ui.select(
                    options=char_options,
                    multiple=True,
                    value=[cid for cid in sc.character_ids if cid in char_options],
                ).props("outlined dense use-chips").classes("w-full")

            with ui.column().classes("col"):
                ui.label("Location").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
                loc_sel = ui.select(
                    options=loc_options,
                    value=sc.location_id if sc.location_id in loc_options else None,
                    clearable=True,
                ).props("outlined dense").classes("w-full")

        # Row 3: Protagonist Interaction Summary
        with ui.column().classes("w-full q-mb-md"):
            ui.label("Protagonist interaction summary").style("font-size: 12px; font-weight: 600; color: #2D2A33;")
            summary_in = ui.input(value=sc.summary).props("outlined dense").classes("w-full")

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
                    ui.label("Manuscript").style("font-size: 11.5px; color: #8A8494;")

                prose_in = ui.textarea(value=sc.prose_text, placeholder="Write scene prose or draft with AI Assistant...").props(
                    "borderless autogrow rows=5"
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
            story.add_card(new_scene)
            if ch is not None:
                ch.scene_ids.append(new_scene.id)
            repo.save_story(story)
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
            repo.save_story(story)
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
                on_click=lambda: add_char_dialog.open(),
            ).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; font-weight: 600; padding: 8px 16px;"
            )

        with ui.row().classes("w-full items-center justify-between q-mb-sm"):
            ui.label("CAST DIRECTORY").classes("section-kicker")
            ui.label(f"{len(story.characters)} characters").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for idx, c in enumerate(story.characters.values()):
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
                                linked = [story.locations[lid] for lid in c.location_ids if lid in story.locations]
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
                on_click=lambda: add_loc_dialog.open(),
            ).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF; border-radius: 9px; font-weight: 600; padding: 8px 16px;"
            )

        with ui.row().classes("w-full items-center justify-between q-mb-sm"):
            ui.label("LOCATION DIRECTORY").classes("section-kicker")
            ui.label(f"{len(story.locations)} locations").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for idx, loc in enumerate(story.locations.values()):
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
            ui.label(f"{len(story.topics)} cards").style("font-size: 12px; color: #7D7887;")

        with ui.grid(columns=2).classes("w-full gap-4"):
            for t in story.topics.values():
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
            story.add_card(t)
            repo.save_story(story)
            notify_ok("Blank topic card added.")
            render_all.refresh()
        except DomainError as exc:
            notify_error(exc)

    def delete_card(card_id: str) -> None:
        try:
            service.delete_card_safely(story, card_id, force_unlink=False)
            if state["selected_scene_id"] == card_id:
                state["selected_scene_id"] = next(iter(story.scenes.keys()), None)
            c_locs.options = {lid: l.name for lid, l in story.locations.items()}
            c_locs.value = [lid for lid in (c_locs.value or []) if lid in story.locations]
            c_locs.update()
            notify_ok("Card removed.")
            render_all.refresh()
            render_ai_drawer_body.refresh()
        except DomainError as exc:
            notify_error(exc)
            render_all.refresh()

    # DIALOGS
    with ui.dialog() as add_chapter_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 360px;"):
        ui.label("New Chapter").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        ch_title_in = ui.input("Chapter Title", value=f"Chapter {len(story.chapters) + 1:02d}").props("outlined dense").classes("w-full q-my-sm")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button("Cancel", on_click=add_chapter_dialog.close).props("flat no-caps")
            ui.button(
                "Create",
                on_click=lambda: (
                    story.chapters.append(Chapter(title=ch_title_in.value or "Untitled Chapter")),
                    state.update({"chapter_idx": len(story.chapters) - 1}),
                    repo.save_story(story),
                    add_chapter_dialog.close(),
                    notify_ok("Chapter created."),
                    render_all.refresh(),
                ),
            ).props("unelevated no-caps").style("background-color: #523B8C; color: #FFFFFF;")

    with ui.dialog() as add_char_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 420px;"):
        ui.label("Add Character").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        c_name = ui.input("Name").props("outlined dense").classes("w-full")
        c_bg = ui.textarea("Background").props("outlined dense rows=2").classes("w-full")
        c_pers = ui.textarea("Personality").props("outlined dense rows=2").classes("w-full")
        c_locs = ui.select(
            options={lid: l.name for lid, l in story.locations.items()},
            multiple=True,
            label="Linked locations",
        ).props("outlined dense use-chips").classes("w-full")

        def submit_character() -> None:
            try:
                card = CharacterCard(
                    name=c_name.value or "",
                    background=c_bg.value or "",
                    personality=c_pers.value or "",
                    location_ids=list(c_locs.value or []),
                )
                story.add_card(card)
                repo.save_story(story)
                c_name.value = ""
                c_bg.value = ""
                c_pers.value = ""
                c_locs.value = []
                add_char_dialog.close()
                notify_ok("Character added.")
                render_all.refresh()
            except DomainError as exc:
                notify_error(exc)

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=add_char_dialog.close).props("flat no-caps")
            ui.button("Add Character", on_click=submit_character).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

    with ui.dialog() as add_loc_dialog, ui.card().classes("editorial-card q-pa-md").style("min-width: 420px;"):
        ui.label("Add Location").classes("font-serif-editorial").style("font-size: 20px; font-weight: 500;")
        l_name = ui.input("Location Name").props("outlined dense").classes("w-full")
        l_atm = ui.textarea("Atmosphere").props("outlined dense rows=2").classes("w-full")
        l_sens = ui.textarea("Sensory details").props("outlined dense rows=2").classes("w-full")

        def submit_location() -> None:
            try:
                card = LocationCard(
                    name=l_name.value or "",
                    atmosphere=l_atm.value or "",
                    sensory_details=l_sens.value or "",
                )
                story.add_card(card)
                repo.save_story(story)
                l_name.value = ""
                l_atm.value = ""
                l_sens.value = ""
                c_locs.options = {lid: l.name for lid, l in story.locations.items()}
                c_locs.update()
                add_loc_dialog.close()
                notify_ok("Location added.")
                render_all.refresh()
            except DomainError as exc:
                notify_error(exc)

        with ui.row().classes("w-full justify-end gap-2 q-mt-sm"):
            ui.button("Cancel", on_click=add_loc_dialog.close).props("flat no-caps")
            ui.button("Add Location", on_click=submit_location).props("unelevated no-caps").style(
                "background-color: #523B8C; color: #FFFFFF;"
            )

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
                    repo.save_story(story)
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

    render_all()


@ui.page("/")
def index() -> None:
    create_app()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Non-Linear Story & Scene Graph Editor", reload=False)

