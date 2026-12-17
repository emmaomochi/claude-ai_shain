from app.models.project import Project, ProjectStatus
from app.services.audience_presets import (
    MARKETING_PERSONAS,
    PR_MEDIA_PERSONAS,
    augment_requirement,
    build_audience_entities,
    get_report_guide,
    normalize_mode,
    normalize_size,
)
from app.services.oasis_profile_generator import OasisProfileGenerator


def test_general_mode_adds_nothing():
    assert build_audience_entities("general") == []
    assert augment_requirement("req", "general") == "req"
    assert get_report_guide("general") == ""


def test_unknown_values_fall_back_to_defaults():
    assert normalize_mode("bogus") == "general"
    assert normalize_mode(None) == "general"
    assert normalize_size("huge") == "standard"


def test_pr_media_sizes():
    small = build_audience_entities("pr_media", "small")
    standard = build_audience_entities("pr_media", "standard")
    large = build_audience_entities("pr_media", "large")

    assert 0 < len(small) < len(standard) == len(PR_MEDIA_PERSONAS)
    assert len(large) == 2 * len(standard)
    assert all(e.get_entity_type() == "Journalist" for e in small)


def test_entities_have_unique_stable_ids_and_names():
    for mode in ("pr_media", "marketing"):
        first = build_audience_entities(mode, "large")
        second = build_audience_entities(mode, "large")
        assert [e.uuid for e in first] == [e.uuid for e in second]
        assert len({e.uuid for e in first}) == len(first)
        assert len({e.name for e in first}) == len(first)
        assert all(e.uuid.startswith("preset-") for e in first)
        assert all(e.summary for e in first)


def test_preset_types_are_generated_as_individuals():
    generator = OasisProfileGenerator.__new__(OasisProfileGenerator)
    types = {p.entity_type for p in PR_MEDIA_PERSONAS + MARKETING_PERSONAS}
    assert all(generator._is_individual_entity(t) for t in types)


def test_requirement_and_report_guides():
    assert "広報モード" in augment_requirement("このリリースの反応", "pr_media")
    assert augment_requirement("このリリースの反応", "pr_media").startswith("このリリースの反応")
    assert "掲載可能性" in get_report_guide("pr_media")
    assert "炎上" in get_report_guide("marketing")


def test_project_round_trip_keeps_audience_settings():
    project = Project(
        project_id="proj_x", name="x", status=ProjectStatus.CREATED,
        created_at="", updated_at="", audience_mode="pr_media", audience_size="small",
    )
    restored = Project.from_dict(project.to_dict())
    assert restored.audience_mode == "pr_media"
    assert restored.audience_size == "small"

    legacy = Project.from_dict({"project_id": "old", "status": "created"})
    assert legacy.audience_mode == "general"
    assert legacy.audience_size == "standard"


def test_prepare_simulation_injects_presets_and_mode_guide(tmp_path, monkeypatch):
    from app.services import simulation_manager as sm
    from app.services.simulation_manager import SimulationManager, SimulationState, SimulationStatus
    from app.services.zep_entity_reader import EntityNode, FilteredEntities

    company = EntityNode(uuid="u1", name="発表企業", labels=["Entity", "Company"], summary="", attributes={})
    captured = {}

    class Reader:
        def filter_defined_entities(self, **kwargs):
            return FilteredEntities(entities=[company], entity_types={"Company"}, total_count=1, filtered_count=1)

    class Generator:
        def __init__(self, **kwargs):
            pass

        def generate_profiles_from_entities(self, entities, **kwargs):
            captured["entities"] = list(entities)
            return []

        def save_profiles(self, **kwargs):
            pass

    class Params:
        generation_reasoning = ""

        def to_json(self):
            return "{}"

    class ConfigGenerator:
        def generate_config(self, **kwargs):
            captured["requirement"] = kwargs["simulation_requirement"]
            captured["config_entities"] = kwargs["entities"]
            return Params()

    monkeypatch.setattr(SimulationManager, "SIMULATION_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(sm, "ZepEntityReader", Reader)
    monkeypatch.setattr(sm, "OasisProfileGenerator", Generator)
    monkeypatch.setattr(sm, "SimulationConfigGenerator", ConfigGenerator)

    manager = SimulationManager()
    manager._save_simulation_state(SimulationState(
        simulation_id="sim_pr", project_id="p", graph_id="g", status=SimulationStatus.CREATED,
    ))
    state = manager.prepare_simulation(
        simulation_id="sim_pr",
        simulation_requirement="このリリースは記事になるか",
        document_text="",
        audience_mode="pr_media",
        audience_size="small",
    )

    expected = 1 + len(build_audience_entities("pr_media", "small"))
    assert state.entities_count == expected
    assert "Journalist" in state.entity_types and "Company" in state.entity_types
    assert len(captured["entities"]) == expected
    assert captured["entities"][0].name == "発表企業"
    assert len(captured["config_entities"]) == expected
    assert "広報モード" in captured["requirement"]
