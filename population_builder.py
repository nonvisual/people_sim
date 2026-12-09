"""Build a local-only survey-grounded pilot panel from the 2026 public export."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

SOURCE_COMMIT = "9dd5c163b7ec09ce5503f711c37a99dbd80ff3c7"
QUESTION_BANK_COMMIT = "aabbed8cbfd57ca83bddb5d401d15962041fa6a6"
SOURCE_SHA256 = "ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c"
SCHEMA_SHA256 = "0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63"
SOURCE_SIZE_BYTES = 122_407_316
SCHEMA_SIZE_BYTES = 93_937
METHODOLOGY_RECORDED_ROWS = 39_266
METHODOLOGY_VALID_ROWS = 30_903

SOURCE_URL = (
    "https://github.com/StackExchange/Survey/blob/"
    f"{SOURCE_COMMIT}/packages/archive/2026/survey_results_public.csv"
)
SCHEMA_URL = (
    "https://github.com/StackExchange/Survey/blob/"
    f"{SOURCE_COMMIT}/packages/archive/2026/survey_results_schema.csv"
)
QUESTION_BASE_URL = (
    f"https://github.com/StackExchange/Survey/tree/{QUESTION_BANK_COMMIT}/questions"
)
METHODOLOGY_URL = "https://survey.stackoverflow.co/2026/methodology"

SOURCE_PATH = Path("data/survey_results_public_2026.csv")
SCHEMA_PATH = Path("data/survey_results_schema_2026.csv")
REPORT_PATH = Path("data/population_2026_summary.json")
PANEL_PATH = Path("data/generated/panel_2026.json")

COUNTRY_FIELD = "Country"
ROLE_FIELD = "Role"
WORK_EXPERIENCE_FIELD = "WorkExp"
COMMUNITY_PLATFORMS_FIELD = "CommPlatHaveWorkedWith"
REQUIRED_FIELDS = (
    COUNTRY_FIELD,
    ROLE_FIELD,
    WORK_EXPERIENCE_FIELD,
    COMMUNITY_PLATFORMS_FIELD,
)
MISSING_VALUES = {"", "NA"}
DEVELOPER_ROLE_PREFIX = "Developer,"
LINKEDIN_OPTION = "LinkedIn"
MIN_PUBLIC_CELL_SIZE = 10
PANEL_SIZE = 10
REPORT_VERSION = "2026.1"
PROMPT_VERSION = "aggregate-claim-order-v1"

OLLAMA_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
OLLAMA_MODEL_DIGEST = "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0"
OLLAMA_API = "http://127.0.0.1:11434"

PANEL_FIELD_NAMES = {
    "panel_label",
    "archetype",
    "country",
    "role",
    "professional_experience_band",
    "linkedin_technology_use",
    "attitudes_and_motivations",
    "card",
}
FORBIDDEN_EXPORT_KEYS = {
    "id",
    "responseid",
    "respondentid",
    "respondent_id",
    "response_id",
    "source_row",
    "row_number",
    "email",
}


@dataclass(frozen=True)
class CandidateProfile:
    """Only the minimal profile fields needed for the local pilot are retained."""

    role: str
    professional_experience_years: Decimal


@dataclass(frozen=True)
class PopulationAnalysis:
    report: dict[str, Any]
    candidates: tuple[CandidateProfile, ...]


def _is_missing(value: str | None) -> bool:
    return value is None or value.strip() in MISSING_VALUES


def _parse_work_experience(value: str | None) -> Decimal | None:
    if _is_missing(value):
        return None
    assert value is not None
    try:
        years = Decimal(value.strip())
    except InvalidOperation:
        return None
    return years if years.is_finite() else None


def _has_linkedin_selection(value: str | None) -> bool:
    if _is_missing(value):
        return False
    assert value is not None
    return LINKEDIN_OPTION in {option.strip() for option in value.split(";")}


def sample_categorical(probabilities: dict[str, float], draw: float) -> str:
    """Draw one option from a probability map using an explicit uniform draw."""
    if not probabilities:
        raise ValueError("A categorical distribution must contain at least one option")
    if not math.isfinite(draw) or not 0 <= draw < 1:
        raise ValueError("The sampling draw must be finite and in [0, 1)")
    if any(
        not math.isfinite(probability) or probability < 0
        for probability in probabilities.values()
    ):
        raise ValueError("Categorical probabilities must be finite and non-negative")

    total = sum(probabilities.values())
    if total <= 0:
        raise ValueError("Categorical probabilities must have a positive sum")

    threshold = draw * total
    cumulative = 0.0
    last_positive_option = ""
    for option, probability in probabilities.items():
        if probability > 0:
            last_positive_option = option
        cumulative += probability
        if threshold < cumulative:
            return option
    return last_positive_option


def _experience_band(years: Decimal) -> str:
    if years <= 5:
        return "0–5 years"
    if years <= 10:
        return ">5–10 years"
    return ">10 years"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _filter_step(name: str, included: int, previous_count: int) -> dict[str, Any]:
    return {
        "filter": name,
        "included": included,
        "excluded": previous_count - included,
    }


def _experience_groups(
    candidates: tuple[CandidateProfile, ...],
) -> list[dict[str, Any]]:
    counts = Counter(
        _experience_band(candidate.professional_experience_years)
        for candidate in candidates
    )
    ordered_bands = ("0–5 years", ">5–10 years", ">10 years")
    groups = []
    for band in ordered_bands:
        count = counts[band]
        groups.append(
            {
                "experience_band": band,
                "count": count if count >= MIN_PUBLIC_CELL_SIZE else None,
                "status": (
                    "reported"
                    if count >= MIN_PUBLIC_CELL_SIZE
                    else "suppressed_small_cell"
                ),
                "field_provenance": {
                    "experience_band": "derived",
                    "count": "observed",
                },
            }
        )
    return groups


def analyze_source(
    source_path: Path,
    *,
    expected_sha256: str | None = SOURCE_SHA256,
    schema_path: Path | None = None,
    expected_schema_sha256: str | None = None,
) -> PopulationAnalysis:
    """Validate the pinned source and compute aggregate-only cohort statistics."""
    actual_sha256 = _sha256(source_path)
    if expected_sha256 is not None and actual_sha256 != expected_sha256:
        raise ValueError(
            f"Source checksum mismatch: expected {expected_sha256}, "
            f"received {actual_sha256}"
        )
    source_size_bytes = source_path.stat().st_size
    if expected_sha256 is not None and source_size_bytes != SOURCE_SIZE_BYTES:
        raise ValueError(
            f"Source size mismatch: expected {SOURCE_SIZE_BYTES}, "
            f"received {source_size_bytes}"
        )
    if schema_path is None:
        if expected_schema_sha256 is not None:
            raise ValueError("A schema path is required for the pinned source")
        actual_schema_sha256 = None
        schema_size_bytes = None
    else:
        actual_schema_sha256 = _sha256(schema_path)
        if (
            expected_schema_sha256 is not None
            and actual_schema_sha256 != expected_schema_sha256
        ):
            raise ValueError(
                f"Schema checksum mismatch: expected {expected_schema_sha256}, "
                f"received {actual_schema_sha256}"
            )
        schema_size_bytes = schema_path.stat().st_size
        if (
            expected_schema_sha256 is not None
            and schema_size_bytes != SCHEMA_SIZE_BYTES
        ):
            raise ValueError(
                f"Schema size mismatch: expected {SCHEMA_SIZE_BYTES}, "
                f"received {schema_size_bytes}"
            )

    missingness = Counter()
    germany_count = 0
    developer_count = 0
    experienced_developer_count = 0
    eligible_count = 0
    candidates: list[CandidateProfile] = []
    has_validity_flag = False

    with source_path.open(newline="", encoding="utf-8-sig") as source_file:
        reader = csv.DictReader(source_file)
        headers = set(reader.fieldnames or ())
        missing_fields = set(REQUIRED_FIELDS) - headers
        if missing_fields:
            raise ValueError(
                "Source is missing required columns: "
                + ", ".join(sorted(missing_fields))
            )
        has_validity_flag = "valid_response" in headers

        source_rows = 0
        for row in reader:
            source_rows += 1
            for field in REQUIRED_FIELDS:
                if _is_missing(row.get(field)):
                    missingness[field] += 1

            if row.get(COUNTRY_FIELD) != "Germany":
                continue
            germany_count += 1

            role = row.get(ROLE_FIELD) or ""
            if not role.startswith(DEVELOPER_ROLE_PREFIX):
                continue
            developer_count += 1

            work_experience = _parse_work_experience(row.get(WORK_EXPERIENCE_FIELD))
            if work_experience is None or work_experience <= 0:
                continue
            experienced_developer_count += 1

            if not _has_linkedin_selection(row.get(COMMUNITY_PLATFORMS_FIELD)):
                continue
            eligible_count += 1
            candidates.append(
                CandidateProfile(
                    role=role,
                    professional_experience_years=work_experience,
                )
            )

    candidate_tuple = tuple(candidates)
    report: dict[str, Any] = {
        "report_version": REPORT_VERSION,
        "source": {
            "publisher": "Stack Exchange / Stack Overflow",
            "file": "survey_results_public.csv",
            "url": SOURCE_URL,
            "archive_commit": SOURCE_COMMIT,
            "sha256": actual_sha256,
            "size_bytes": source_size_bytes,
            "schema_file": "survey_results_schema.csv",
            "schema_url": SCHEMA_URL,
            "schema_sha256": actual_schema_sha256,
            "schema_size_bytes": schema_size_bytes,
            "question_bank_commit": QUESTION_BANK_COMMIT,
            "question_bank_url": QUESTION_BASE_URL,
            "methodology_url": METHODOLOGY_URL,
            "source_rows": source_rows,
            "published_valid_rows": source_rows,
            "validity_flag_column_present": has_validity_flag,
            "validity_note": (
                "The official public results CSV is the published valid-response "
                "export. Its schema has no row-level valid_response flag, so the "
                "pipeline uses the pinned official export and does not recreate "
                "validity screening on withheld invalid responses."
            ),
            "official_methodology_recorded_rows": METHODOLOGY_RECORDED_ROWS,
            "official_methodology_valid_rows": METHODOLOGY_VALID_ROWS,
            "official_methodology_not_marked_valid_rows": (
                METHODOLOGY_RECORDED_ROWS - METHODOLOGY_VALID_ROWS
            ),
            "license": "ODbL 1.0; individual contents DbCL 1.0",
            "attribution": "Stack Overflow Developer Survey, Stack Exchange Inc.",
        },
        "cohort_rule": {
            "country": "Country == 'Germany'",
            "developer_role": (
                "Role begins with 'Developer,'; Role asks for current role or "
                "the role held for the most time in the past year."
            ),
            "professional_experience": (
                "WorkExp is a parseable, finite number greater than zero; this "
                "requires positive self-reported professional work experience."
            ),
            "platform_use": (
                "CommPlatHaveWorkedWith includes 'LinkedIn'; the instrument asks "
                "which platforms were used considerably or consistently for "
                "technology-related content or purposes in the past year."
            ),
            "employment_status": (
                "Employment status is not a filter. This retains eligible "
                "contractors/freelancers and recently working developers where "
                "their Role and positive WorkExp answers support eligibility."
            ),
            "missing_value_tokens": ["", "NA"],
        },
        "filter_steps": [
            _filter_step("Country == Germany", germany_count, source_rows),
            _filter_step(
                "Role begins with 'Developer,'",
                developer_count,
                germany_count,
            ),
            _filter_step(
                "WorkExp is finite and greater than zero",
                experienced_developer_count,
                developer_count,
            ),
            _filter_step(
                "LinkedIn selected for past-year technology-related use",
                eligible_count,
                experienced_developer_count,
            ),
        ],
        "cohort_size": eligible_count,
        "missingness": {
            "denominator": source_rows,
            "token_rule": "blank or literal NA is missing",
            "fields": {
                field: {
                    "missing": missingness[field],
                    "nonmissing": source_rows - missingness[field],
                }
                for field in REQUIRED_FIELDS
            },
        },
        "public_cell_suppression": {
            "minimum_cell_size": MIN_PUBLIC_CELL_SIZE,
            "experience_bands": _experience_groups(candidate_tuple),
            "note": (
                "These are unweighted counts within a self-selected survey "
                "sample, not population prevalence estimates."
            ),
        },
        "limitations": [
            "The survey is self-selected and does not represent all German developers.",
            "Platform use is self-reported and does not establish LinkedIn feed exposure.",
            "The survey contains no reactions to the supplied prototype stimuli.",
            "Outputs are exploratory synthetic reaction maps, not behavior predictions.",
        ],
    }
    return PopulationAnalysis(report=report, candidates=candidate_tuple)


def _claim_groups(report: dict[str, Any]) -> list[dict[str, Any]]:
    count_by_band = {
        group["experience_band"]: group["count"]
        for group in report["public_cell_suppression"]["experience_bands"]
        if group["status"] == "reported"
    }
    groups = []
    for band in ("0–5 years", ">5–10 years", ">10 years"):
        count = count_by_band.get(band)
        if count is None:
            continue
        group_id = re.sub(r"[^a-z0-9]+", "-", band.lower()).strip("-")
        groups.append(
            {
                "id": group_id,
                "experience_band": band,
                "count": count,
                "claims": [
                    {
                        "id": "experience_band",
                        "text": (
                            "Reported professional work experience is in the "
                            f"{band} band."
                        ),
                    },
                    {
                        "id": "group_count",
                        "text": (
                            f"This group contains {count} eligible survey responses."
                        ),
                    },
                    {
                        "id": "cohort_definition",
                        "text": (
                            "Eligible respondents report living in Germany, a "
                            "developer role, positive professional work "
                            "experience, and LinkedIn use for technology-related "
                            "purposes in the past year."
                        ),
                    },
                ],
            }
        )
    return groups


def build_llm_prompt(groups: list[dict[str, Any]]) -> str:
    """Expose aggregate counts and safe claim IDs only, never panel rows."""
    payload = [
        {
            "id": group["id"],
            "experience_band": group["experience_band"],
            "eligible_count": group["count"],
            "allowed_claim_ids": [claim["id"] for claim in group["claims"]],
        }
        for group in groups
    ]
    return (
        "You are an offline formatter for aggregate survey summaries. "
        "Return JSON only. For each supplied group, list every allowed claim ID "
        "exactly once in the order that reads best. Do not add text, facts, "
        "claims, keys, or IDs. Do not infer attitudes, identity, motives, or "
        "behavior. Output schema: "
        '{"groups":[{"id":"<group id>","claim_ids":["<allowed claim id>"]}]}.\n'
        "Aggregate input:\n" + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    )


def validate_claim_order(
    output: dict[str, Any],
    groups: list[dict[str, Any]],
) -> dict[str, list[str]]:
    """Reject any generated content except an ordering of approved claim IDs."""
    if (
        not isinstance(output, dict)
        or set(output) != {"groups"}
        or not isinstance(output["groups"], list)
    ):
        raise ValueError("LLM output must contain only a groups list")

    expected = {group["id"]: group for group in groups}
    ordered: dict[str, list[str]] = {}
    for result in output["groups"]:
        if not isinstance(result, dict) or set(result) != {"id", "claim_ids"}:
            raise ValueError("Each LLM group must contain only id and claim_ids")
        group_id = result["id"]
        claim_ids = result["claim_ids"]
        if (
            not isinstance(group_id, str)
            or group_id not in expected
            or group_id in ordered
        ):
            raise ValueError("LLM returned an unknown or duplicate group")
        allowed = {claim["id"] for claim in expected[group_id]["claims"]}
        if (
            not isinstance(claim_ids, list)
            or not all(isinstance(claim_id, str) for claim_id in claim_ids)
            or len(claim_ids) != len(allowed)
            or len(set(claim_ids)) != len(claim_ids)
            or set(claim_ids) != allowed
        ):
            raise ValueError("LLM must order every allowed claim exactly once")
        ordered[group_id] = claim_ids

    if set(ordered) != set(expected):
        raise ValueError("LLM omitted one or more aggregate groups")
    return ordered


def _ollama_json(prompt: str, groups: list[dict[str, Any]]) -> dict[str, Any]:
    tags_request = Request(f"{OLLAMA_API}/api/tags", method="GET")
    try:
        with urlopen(tags_request, timeout=10) as response:
            tags = json.loads(response.read().decode("utf-8"))
    except (OSError, URLError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Local Ollama is unavailable. Start `ollama serve` and make sure "
            f"{OLLAMA_MODEL} is installed."
        ) from error

    model = next(
        (item for item in tags.get("models", []) if item.get("name") == OLLAMA_MODEL),
        None,
    )
    if model is None:
        raise RuntimeError(f"Local Ollama model {OLLAMA_MODEL!r} is not installed.")
    if model.get("digest", "").removeprefix("sha256:") != OLLAMA_MODEL_DIGEST:
        raise RuntimeError(
            "Installed Ollama model digest does not match the pinned "
            f"{OLLAMA_MODEL} build."
        )

    group_ids = [group["id"] for group in groups]
    claim_ids = sorted({claim["id"] for group in groups for claim in group["claims"]})
    schema = {
        "type": "object",
        "properties": {
            "groups": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "enum": group_ids},
                        "claim_ids": {
                            "type": "array",
                            "items": {"type": "string", "enum": claim_ids},
                        },
                    },
                    "required": ["id", "claim_ids"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["groups"],
        "additionalProperties": False,
    }
    request_body = json.dumps(
        {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "format": schema,
            "stream": False,
            "options": {"temperature": 0, "seed": 2026, "num_predict": 512},
        }
    ).encode("utf-8")
    request = Request(
        f"{OLLAMA_API}/api/generate",
        data=request_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=300) as response:
            generation = json.loads(response.read().decode("utf-8"))
        return json.loads(generation["response"])
    except (OSError, URLError, KeyError, json.JSONDecodeError) as error:
        raise RuntimeError("The local aggregate renderer failed.") from error


def render_aggregate_descriptions(
    report: dict[str, Any],
    *,
    generator: Any | None = None,
) -> dict[str, Any]:
    """Use a local model only to order pre-approved aggregate claim sentences."""
    groups = _claim_groups(report)
    if not groups:
        return {
            "method": "not_generated_no_groups_meet_minimum_cell_size",
            "groups": [],
        }
    prompt = build_llm_prompt(groups)
    raw_output = (
        generator(prompt, groups)
        if generator is not None
        else _ollama_json(prompt, groups)
    )
    ordered = validate_claim_order(raw_output, groups)
    claims_by_group = {
        group["id"]: {claim["id"]: claim["text"] for claim in group["claims"]}
        for group in groups
    }
    return {
        "method": "offline_llm_orders_fixed_aggregate_claims",
        "model": OLLAMA_MODEL,
        "model_digest": f"sha256:{OLLAMA_MODEL_DIGEST}",
        "prompt_version": PROMPT_VERSION,
        "validation": "all approved claims used exactly once; no free-form model text",
        "groups": [
            {
                "experience_band": group["experience_band"],
                "count": group["count"],
                "description": " ".join(
                    claims_by_group[group["id"]][claim_id]
                    for claim_id in ordered[group["id"]]
                ),
                "field_provenance": {
                    "experience_band": "derived",
                    "count": "observed",
                    "description": "generated",
                },
            }
            for group in groups
        ],
    }


def _panel_card(role: str, band: str) -> str:
    return (
        "Survey-derived profile from a respondent reporting residence in Germany. "
        f"Reported role (current or held for most of the past year): {role}. "
        f"Derived professional work-experience band: {band}. "
        "The respondent selected LinkedIn for technology-related use in the past "
        "year; this does not establish feed exposure. Attitudes and motivations "
        "are unknown."
    )


def create_panel(
    candidates: tuple[CandidateProfile, ...],
    *,
    seed: int,
    source_sha256: str,
) -> dict[str, Any]:
    if len(candidates) < PANEL_SIZE:
        raise ValueError(
            f"Need at least {PANEL_SIZE} eligible respondents; found {len(candidates)}"
        )
    ranked_positions = sorted(
        range(len(candidates)),
        key=lambda position: hashlib.sha256(f"{seed}:{position}".encode()).digest(),
    )
    selected = [candidates[position] for position in ranked_positions[:PANEL_SIZE]]
    members = []
    for index, candidate in enumerate(selected, start=1):
        band = _experience_band(candidate.professional_experience_years)
        name = f"Panel member {index:02d}"
        archetype = "Survey-derived developer profile"
        card = _panel_card(candidate.role, band)
        members.append(
            {
                "name": name,
                "archetype": archetype,
                "card": card,
                "fields": {
                    "panel_label": {
                        "value": name,
                        "provenance": "generated",
                        "method": "Synthetic local display label",
                    },
                    "archetype": {
                        "value": archetype,
                        "provenance": "generated",
                        "method": "Fixed non-attitudinal label",
                    },
                    "country": {
                        "value": "Germany",
                        "provenance": "observed",
                        "source_field": COUNTRY_FIELD,
                    },
                    "role": {
                        "value": candidate.role,
                        "provenance": "observed",
                        "source_field": ROLE_FIELD,
                    },
                    "professional_experience_band": {
                        "value": band,
                        "provenance": "derived",
                        "source_field": WORK_EXPERIENCE_FIELD,
                        "derivation": "Grouped positive WorkExp into 0–5, >5–10, >10 years.",
                    },
                    "linkedin_technology_use": {
                        "value": (
                            "Selected LinkedIn for technology-related use in the past year"
                        ),
                        "provenance": "observed",
                        "source_field": COMMUNITY_PLATFORMS_FIELD,
                    },
                    "attitudes_and_motivations": {
                        "value": None,
                        "provenance": "unknown",
                    },
                    "card": {
                        "value": card,
                        "provenance": "generated",
                        "method": "Fixed template; no LLM or row-level content",
                    },
                },
            }
        )
    return {
        "panel_version": REPORT_VERSION,
        "seed": seed,
        "source_sha256": source_sha256,
        "selection": (
            "Deterministic SHA-256 rank of the seed and eligible-candidate "
            "position in pinned source-file order; candidates are selected "
            "without replacement and source row identifiers are not retained."
        ),
        "members": members,
    }


def run_ab_with_fixed_panel(
    runner: Any,
    stimulus_a: str,
    stimulus_b: str,
    panel: list[dict[str, Any]],
) -> tuple[Any, Any]:
    """Run both A/B variants against the exact same loaded panel object."""
    return (
        runner(stimulus_a, panel=panel),
        runner(stimulus_b, panel=panel),
    )


def _assert_no_identifiers(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.casefold() in FORBIDDEN_EXPORT_KEYS:
                raise ValueError(f"Forbidden identifier field in output: {key}")
            _assert_no_identifiers(child)
    elif isinstance(value, list):
        for child in value:
            _assert_no_identifiers(child)


def load_panel(path: Path = PANEL_PATH) -> list[dict[str, Any]]:
    """Load a locally generated panel and validate its minimal, safe shape."""
    if not path.exists():
        raise FileNotFoundError(
            f"Local panel not found at {path}. Run "
            "`uv run python population_builder.py --write-panel` first."
        )
    panel_file = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(panel_file, dict):
        raise ValueError("Panel artifact must contain a JSON object")
    expected_top_level = {
        "panel_version",
        "seed",
        "source_sha256",
        "selection",
        "members",
    }
    if set(panel_file) != expected_top_level:
        raise ValueError("Panel artifact has unexpected or missing top-level fields")
    members = panel_file.get("members")
    if not isinstance(members, list) or len(members) != PANEL_SIZE:
        raise ValueError(f"Panel artifact must contain exactly {PANEL_SIZE} members")
    _assert_no_identifiers(panel_file)
    for member in members:
        if not isinstance(member, dict):
            raise ValueError("Each panel member must be a JSON object")
        if set(member) != {"name", "archetype", "card", "fields"}:
            raise ValueError("Panel member has unexpected or missing fields")
        if not all(
            isinstance(member[key], str) for key in ("name", "archetype", "card")
        ):
            raise ValueError("Panel display fields must be strings")
        if not isinstance(member["fields"], dict):
            raise ValueError("Panel fields must be a JSON object")
        if set(member["fields"]) != PANEL_FIELD_NAMES:
            raise ValueError("Panel has unexpected or missing profile attributes")
        for field in member["fields"].values():
            if not isinstance(field, dict) or field.get("provenance") not in {
                "observed",
                "derived",
                "generated",
                "unknown",
            }:
                raise ValueError("Panel field has an invalid provenance label")
    return members


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    _assert_no_identifiers(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE_PATH)
    parser.add_argument("--schema", type=Path, default=SCHEMA_PATH)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--report-output", type=Path, default=REPORT_PATH)
    parser.add_argument(
        "--write-panel",
        action="store_true",
        help=f"write a local-only 10-member panel to {PANEL_PATH}",
    )
    parser.add_argument(
        "--render-archetypes",
        action="store_true",
        help="use the pinned local Ollama model to order aggregate-only claims",
    )
    parser.add_argument(
        "--stdout-only",
        action="store_true",
        help="print the aggregate report without writing report or panel files",
    )
    args = parser.parse_args(argv)

    try:
        if args.stdout_only and args.write_panel:
            raise ValueError("--stdout-only cannot be combined with --write-panel")
        output_path = args.report_output.resolve()
        input_paths = {
            args.source.resolve(),
            args.schema.resolve(),
            PANEL_PATH.resolve(),
        }
        if not args.stdout_only and output_path in input_paths:
            raise ValueError(
                "Report output must not overwrite an input or panel artifact"
            )
        analysis = analyze_source(
            args.source,
            schema_path=args.schema,
            expected_schema_sha256=SCHEMA_SHA256,
        )
        report = analysis.report
        if args.render_archetypes:
            report["aggregate_descriptions"] = render_aggregate_descriptions(report)
        if args.stdout_only:
            print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
            return 0
        _write_json(args.report_output, report)
        if args.write_panel:
            panel = create_panel(
                analysis.candidates,
                seed=args.seed,
                source_sha256=report["source"]["sha256"],
            )
            _write_json(PANEL_PATH, panel)
        print(
            f"Eligible cohort: {report['cohort_size']}; "
            f"aggregate report: {args.report_output}"
        )
        if args.write_panel:
            print(f"Local-only panel: {PANEL_PATH}")
    except (OSError, ValueError, RuntimeError) as error:
        print(f"population_builder: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
