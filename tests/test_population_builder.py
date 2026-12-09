import csv
import json
import subprocess
from decimal import Decimal
from pathlib import Path

import pytest

from population_builder import (
    CandidateProfile,
    _assert_no_identifiers,
    analyze_source,
    create_panel,
    load_panel,
    main,
    render_aggregate_descriptions,
    run_ab_with_fixed_panel,
    sample_categorical,
)

FIELDS = [
    "ResponseId",
    "Country",
    "Role",
    "WorkExp",
    "CommPlatHaveWorkedWith",
    "PrivateText",
]


@pytest.fixture
def survey_csv(tmp_path: Path) -> Path:
    rows = [
        (
            "public-1",
            "Germany",
            "Developer, back-end",
            "4.5",
            "LinkedIn",
            "must not export",
        ),
        ("public-2", "Germany", "Developer, back-end", "0", "", "must not export"),
        (
            "public-3",
            "Germany",
            "Developer, full-stack",
            "NA",
            "LinkedIn",
            "must not export",
        ),
        ("public-4", "Germany", "AI/ML engineer", "6", "LinkedIn", "must not export"),
        (
            "public-5",
            "France",
            "Developer, back-end",
            "9",
            "LinkedIn",
            "must not export",
        ),
        (
            "public-6",
            "Germany",
            "Developer, full-stack",
            "7.5",
            "Stack Overflow; LinkedIn",
            "must not export",
        ),
        (
            "public-7",
            "Germany",
            "Developer, full-stack",
            "unknown",
            "LinkedIn",
            "must not export",
        ),
        (
            "public-8",
            "Germany",
            "Developer, full-stack",
            "Infinity",
            "LinkedIn",
            "must not export",
        ),
        (
            "public-9",
            "Germany",
            "Developer, full-stack",
            "-1",
            "LinkedIn",
            "must not export",
        ),
        (
            "public-10",
            "Germany",
            "Developer, mobile",
            "2",
            "Stack Overflow",
            "must not export",
        ),
        (
            "public-11",
            "Germany",
            "Developer, mobile",
            "3",
            "linkedin",
            "must not export",
        ),
        (
            "public-12",
            "Germany",
            "Developer, desktop",
            "5.5",
            "LinkedIn ; Other",
            "must not export",
        ),
    ]
    path = tmp_path / "synthetic.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    return path


def test_analyze_source_applies_exact_filters_and_missing_value_rules(
    survey_csv: Path,
) -> None:
    analysis = analyze_source(survey_csv, expected_sha256=None)

    assert analysis.report["source"]["source_rows"] == 12
    assert analysis.report["source"]["published_valid_rows"] == 12
    assert analysis.report["source"]["validity_flag_column_present"] is False
    assert [step["included"] for step in analysis.report["filter_steps"]] == [
        11,
        10,
        5,
        3,
    ]
    assert [step["excluded"] for step in analysis.report["filter_steps"]] == [
        1,
        1,
        5,
        2,
    ]
    assert analysis.report["cohort_size"] == 3
    assert analysis.report["missingness"]["fields"]["WorkExp"]["missing"] == 1
    assert (
        analysis.report["missingness"]["fields"]["CommPlatHaveWorkedWith"]["missing"]
        == 1
    )
    assert len(analysis.candidates) == 3
    assert all(
        candidate.role.startswith("Developer,") for candidate in analysis.candidates
    )

    serialized_report = json.dumps(analysis.report)
    assert "public-1" not in serialized_report
    assert "ResponseId" not in serialized_report
    assert "must not export" not in serialized_report
    assert "public-1" not in repr(analysis.candidates)


def test_source_checksum_mismatch_fails_closed(survey_csv: Path) -> None:
    with pytest.raises(ValueError, match="Source checksum mismatch"):
        analyze_source(survey_csv, expected_sha256="0" * 64)


def test_schema_checksum_mismatch_fails_closed(
    survey_csv: Path,
    tmp_path: Path,
) -> None:
    schema = tmp_path / "schema.csv"
    schema.write_text("column,question\nRole,role\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Schema checksum mismatch"):
        analyze_source(
            survey_csv,
            expected_sha256=None,
            schema_path=schema,
            expected_schema_sha256="0" * 64,
        )


def test_cli_refuses_to_overwrite_a_source_file(tmp_path: Path) -> None:
    source = tmp_path / "source.csv"
    schema = tmp_path / "schema.csv"
    source.write_text("preserve this source", encoding="utf-8")
    schema.write_text("schema", encoding="utf-8")

    result = main(
        [
            "--source",
            str(source),
            "--schema",
            str(schema),
            "--report-output",
            str(source),
        ]
    )

    assert result == 2
    assert source.read_text(encoding="utf-8") == "preserve this source"


def test_stdout_only_cannot_write_panel_artifact() -> None:
    result = main(
        [
            "--stdout-only",
            "--write-panel",
            "--source",
            "missing.csv",
            "--schema",
            "missing-schema.csv",
        ]
    )

    assert result == 2


def test_required_columns_are_checked(survey_csv: Path, tmp_path: Path) -> None:
    incomplete = tmp_path / "incomplete.csv"
    incomplete.write_text("Country,Role\nGermany,Developer\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing required columns"):
        analyze_source(incomplete, expected_sha256=None)


def test_seeded_panel_is_fixed_size_allowlisted_and_has_field_provenance(
    tmp_path: Path,
) -> None:
    candidates = tuple(
        CandidateProfile(
            role="Developer, back-end" if index % 2 else "Developer, full-stack",
            professional_experience_years=Decimal(index + 1),
        )
        for index in range(20)
    )

    first = create_panel(candidates, seed=2026, source_sha256="a" * 64)
    second = create_panel(candidates, seed=2026, source_sha256="a" * 64)
    different_seed = create_panel(candidates, seed=2027, source_sha256="a" * 64)

    assert first == second
    assert first["members"] != different_seed["members"]
    assert len(first["members"]) == 10
    assert [member["name"] for member in first["members"]] == [
        f"Panel member {index:02d}" for index in range(1, 11)
    ]
    for member in first["members"]:
        assert set(member) == {"name", "archetype", "card", "fields"}
        assert member["fields"]["panel_label"]["provenance"] == "generated"
        assert member["fields"]["archetype"]["provenance"] == "generated"
        assert member["fields"]["role"]["provenance"] == "observed"
        assert (
            member["fields"]["professional_experience_band"]["provenance"] == "derived"
        )
        assert member["fields"]["attitudes_and_motivations"] == {
            "value": None,
            "provenance": "unknown",
        }
        assert member["fields"]["card"]["provenance"] == "generated"
        _assert_no_identifiers(member)
        assert "PrivateText" not in json.dumps(member)

    path = tmp_path / "panel.json"
    path.write_text(json.dumps(first), encoding="utf-8")
    assert load_panel(path) == first["members"]


def test_panel_generation_requires_ten_eligible_profiles() -> None:
    candidates = tuple(
        CandidateProfile("Developer, back-end", Decimal("4")) for _ in range(9)
    )

    with pytest.raises(ValueError, match="at least 10 eligible"):
        create_panel(candidates, seed=2026, source_sha256="a" * 64)


def test_panel_loader_rejects_unallowlisted_profile_fields(tmp_path: Path) -> None:
    candidates = tuple(
        CandidateProfile("Developer, back-end", Decimal(index + 1))
        for index in range(10)
    )
    panel = create_panel(candidates, seed=2026, source_sha256="a" * 64)
    panel["members"][0]["fields"]["private_text"] = {
        "value": "should not be in a panel",
        "provenance": "observed",
    }
    path = tmp_path / "panel.json"
    path.write_text(json.dumps(panel), encoding="utf-8")

    with pytest.raises(ValueError, match="unexpected or missing profile attributes"):
        load_panel(path)


def test_ab_comparison_passes_the_same_panel_to_both_stimuli() -> None:
    panel = [{"name": f"Panel member {index:02d}"} for index in range(1, 11)]
    calls: list[tuple[str, list[dict[str, str]]]] = []

    def fake_runner(stimulus: str, *, panel: list[dict[str, str]]) -> str:
        calls.append((stimulus, panel))
        return stimulus

    result = run_ab_with_fixed_panel(fake_runner, "variant A", "variant B", panel)

    assert result == ("variant A", "variant B")
    assert [stimulus for stimulus, _ in calls] == ["variant A", "variant B"]
    assert calls[0][1] is panel
    assert calls[1][1] is panel


@pytest.mark.parametrize(
    ("draw", "expected"),
    [
        (0.0, "excited"),
        (0.249, "excited"),
        (0.25, "supportive"),
        (0.999, "supportive"),
    ],
)
def test_categorical_reroll_samples_each_member_from_probabilities(
    draw: float,
    expected: str,
) -> None:
    probabilities = {"excited": 0.25, "supportive": 0.75}

    assert sample_categorical(probabilities, draw) == expected


def test_categorical_reroll_never_selects_zero_probability_option() -> None:
    probabilities = {"excited": 0.2, "supportive": 0.8, "curious": 0.0}

    assert sample_categorical(probabilities, 0.999999) == "supportive"


@pytest.mark.parametrize(
    "probabilities",
    [
        {},
        {"excited": 0.0, "supportive": 0.0},
        {"excited": -0.1, "supportive": 1.1},
        {"excited": float("nan"), "supportive": 1.0},
    ],
)
def test_categorical_reroll_rejects_invalid_probabilities(
    probabilities: dict[str, float],
) -> None:
    with pytest.raises(ValueError):
        sample_categorical(probabilities, 0.5)


def test_local_llm_receives_only_aggregate_facts_and_cannot_add_claims() -> None:
    report = {
        "public_cell_suppression": {
            "experience_bands": [
                {
                    "experience_band": "0–5 years",
                    "count": 9,
                    "status": "suppressed_small_cell",
                },
                {"experience_band": "0–5 years", "count": 28, "status": "reported"},
                {"experience_band": ">5–10 years", "count": 37, "status": "reported"},
            ]
        }
    }
    observed: dict[str, object] = {}

    def fake_generator(
        prompt: str, groups: list[dict[str, object]]
    ) -> dict[str, object]:
        observed["prompt"] = prompt
        observed["groups"] = groups
        return {
            "groups": [
                {
                    "id": group["id"],
                    "claim_ids": [claim["id"] for claim in reversed(group["claims"])],
                }
                for group in reversed(groups)
            ]
        }

    result = render_aggregate_descriptions(report, generator=fake_generator)
    prompt = str(observed["prompt"])

    assert "ResponseId" not in prompt
    assert "public-1" not in prompt
    assert "PrivateText" not in prompt
    assert "eligible_count" in prompt
    assert len(result["groups"]) == 2
    assert (
        result["validation"]
        == "all approved claims used exactly once; no free-form model text"
    )
    assert all(group["count"] >= 10 for group in result["groups"])
    assert result["groups"][0]["field_provenance"] == {
        "experience_band": "derived",
        "count": "observed",
        "description": "generated",
    }


def test_local_llm_output_with_unknown_or_missing_claim_is_rejected() -> None:
    report = {
        "public_cell_suppression": {
            "experience_bands": [
                {"experience_band": "0–5 years", "count": 12, "status": "reported"}
            ]
        }
    }

    def hallucinating_generator(
        _prompt: str, groups: list[dict[str, object]]
    ) -> dict[str, object]:
        return {
            "groups": [
                {
                    "id": groups[0]["id"],
                    "claim_ids": ["unsupported_personality_claim"],
                }
            ]
        }

    with pytest.raises(ValueError, match="every allowed claim exactly once"):
        render_aggregate_descriptions(report, generator=hallucinating_generator)


def test_small_experience_cells_are_not_published() -> None:
    report = {
        "public_cell_suppression": {
            "experience_bands": [
                {
                    "experience_band": "0–5 years",
                    "count": 9,
                    "status": "suppressed_small_cell",
                },
                {
                    "experience_band": ">5–10 years",
                    "count": 0,
                    "status": "suppressed_small_cell",
                },
                {"experience_band": ">10 years", "count": 15, "status": "reported"},
            ]
        }
    }

    result = render_aggregate_descriptions(
        report,
        generator=lambda *_: {
            "groups": [
                {
                    "id": "10-years",
                    "claim_ids": [
                        "experience_band",
                        "group_count",
                        "cohort_definition",
                    ],
                }
            ]
        },
    )

    assert len(result["groups"]) == 1
    assert result["groups"][0]["experience_band"] == ">10 years"
    assert result["groups"][0]["count"] == 15
    assert "0–5 years" not in json.dumps(result)


def test_git_ignores_local_survey_inputs_and_row_level_outputs() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    paths = [
        "data/survey_results_public_2026.csv",
        "data/survey_results_schema_2026.csv",
        "data/stack_overflow_survey_2022_germany.parquet",
        "data/generated/panel_2026.json",
    ]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", *paths],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    tracked = subprocess.run(
        ["git", "ls-files", "--", *paths],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert set(result.stdout.splitlines()) == set(paths)
    assert tracked.stdout == ""
