#!/usr/bin/env python3
"""Validate agent definition build output for OpenCode, Grok Build, and Claude Code."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from model_registry import (
    DEFAULT_SNAPSHOT,
    check_live,
    check_models,
    find_model_refs,
    grok_xai_errors,
    load_registry,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "opencode.schema.json"

PROMPT_REF = re.compile(r"\{file:\./prompts/([^}]+)\}")
FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
# Models allowed in grok/agents frontmatter. Update when a new model ships.
GROK_MODEL_ALLOWLIST = {"grok-4.7", "grok-4.6", "grok-4.5"}

# Stems in prompts/ whose grok mirrors include tier variants. Every listed
# mirror must stay behaviorally in sync with the canonical prompt.
GROK_MIRRORS: dict[str, list[str]] = {
    "architect": ["architect.md", "architect-premium.md"],
    "just-code": ["just-code.md", "just-code-mid.md", "just-code-pro.md"],
    "test-agent": ["test-agent.md", "test-agent-pro.md"],
    "code-reviewer": ["code-reviewer.md", "code-reviewer-pro.md"],
    "devops": ["devops.md", "devops-pro.md"],
    "qa": ["qa.md", "qa-pro.md"],
    "ui-ux-designer": ["ui-ux-designer.md", "ui-ux-designer-pro.md"],
    "research": ["research.md"],
    "orchestrator": ["orchestrator.md"],
    "introspector": ["introspector.md"],
    "inception": ["inception.md"],
    "grok-review": ["grok-review.md"],
}

# Role-specific contract keywords per stem. Each clause is a tuple of
# alternative substrings; the clause is satisfied when any alternative is
# present. Grok mirrors are shorter and phrase things differently, so the
# check is keyword-presence based rather than sentence matching.
ROLE_KEYWORDS: dict[str, list[tuple[str, ...]]] = {
    "just-code": [
        ("never edit test",),
        ("step 40",),
        ("new child",),
        ("140000",),
        ("never commit secrets",),
        ("secret_scan.py",),
    ],
    "test-agent": [
        ("never modify source", "never modify production"),
        ("git checkout --",),
        ("git reset --hard",),
        ("git clean",),
    ],
    "code-reviewer": [("read-only",), ("security",)],
    "grok-review": [("read-only",), ("security",)],
    "devops": [("roll back",), ("immutable infrastructure", "infrastructure-as-code")],
    "qa": [("pass grade", "pass or fail grade"), ("fail grade", "pass or fail grade")],
    "architect": [("never write production code",)],
    "research": [("never write or edit files",)],
    "orchestrator": [
        ("mdu",),
        ("delegat",),
        ("140000",),
        ("continue this session across mdus",),
        ("cache miss",),
        ("compact and continue",),
        ("repositories the user owns",),
        ("per-action human approval",),
        ("never file upstream",),
        ("run ledger",),
        ("run_ledger.py validate",),
        ("qa_grade",),
        ("model_tier",),
        ("fix_iterations",),
        ("in_progress",),
        ("secret_scan.py",),
        ("never print full secrets",),
        ("prompt regression gate",),
        ("prompt_regression.py gate",),
        ("prompt_regression.py baseline",),
        ("never refresh",),
        # Lowercase on purpose: file text is lowercased before matching, and
        # "dead question" appears only in the QUESTION TOOL block's body, so
        # losing the block fails parity instead of silently passing.
        ("dead question",),
        ("dropped approval gate",),
        ("resume_block.py",),
        ("canonical shape",),
        # MDU-42: grok-named agents stay on xAI account models in every tier.
        ("run only on the user's xai account models",),
    ],
    "ui-ux-designer": [("design",)],
    "introspector": [
        ("agent-improvements.md",),
        ("never edit agent definitions",),
        ("review rejection",),
    ],
    "inception": [
        ("interview",),
        ("spec.md",),
        ("moscow",),
        ("complete enough",),
        ("question",),
    ],
}


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def parse_frontmatter(text: str) -> dict[str, str]:
    match = FRONTMATTER.match(text)
    if not match:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def _check_scratch_permissions(config: dict) -> list[str]:
    """Verify opencode.json grants /tmp and /proc scratch access globally.

    Agents need to read /proc and read/write /tmp scratch space; without a
    top-level ``permissions`` array allowing ``external_directory`` resources,
    OpenCode prompts for access on every such path.
    """
    errors: list[str] = []
    permissions = config.get("permissions")
    if not isinstance(permissions, list):
        errors.append(
            "opencode.json missing top-level 'permissions' array "
            "(needed for /tmp and /proc scratch access)"
        )
        return errors
    allowed = {
        p.get("resource")
        for p in permissions
        if isinstance(p, dict)
        and p.get("action") == "external_directory"
        and p.get("effect") == "allow"
    }
    if "/tmp/**" not in allowed:
        errors.append(
            "opencode.json permissions array must allow external_directory '/tmp/**'"
        )
    if "/proc/**" not in allowed:
        errors.append(
            "opencode.json permissions array must allow external_directory '/proc/**'"
        )
    return errors


def validate_opencode(build_dir: Path) -> list[str]:
    errors: list[str] = []
    config_path = build_dir / "opencode.json"
    prompts_dir = build_dir / "prompts"

    if not config_path.is_file():
        return ["missing opencode.json"]

    try:
        config = load_json(config_path)
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in opencode.json: {exc}"]

    errors.extend(_check_scratch_permissions(config))
    # MDU-42: grok-named agents must resolve to xai/* account models.
    errors.extend(grok_xai_errors(config.get("agents") or {}, label="opencode.json"))

    agents = config.get("agents")
    if not isinstance(agents, dict) or not agents:
        errors.append("opencode.json has no agents")

    for name, definition in (agents or {}).items():
        if not isinstance(definition, dict):
            errors.append(f"agent '{name}' is not an object")
            continue
        system = definition.get("system", "")
        if not isinstance(system, str):
            continue
        match = PROMPT_REF.search(system)
        if not match:
            continue
        prompt_file = prompts_dir / match.group(1)
        if not prompt_file.is_file():
            errors.append(
                f"agent '{name}' references missing prompt: prompts/{match.group(1)}"
            )

    return errors


def validate_grok_agents(build_dir: Path) -> list[str]:
    errors: list[str] = []
    agents_dir = build_dir / "grok" / "agents"
    if not agents_dir.is_dir():
        return ["missing grok/agents/"]

    profiles = sorted(agents_dir.glob("*.md"))
    if not profiles:
        return ["no grok agent profiles in grok/agents/"]

    for profile in profiles:
        text = profile.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        if not meta:
            errors.append(f"grok profile missing YAML frontmatter: {profile.name}")
            continue
        if "name" not in meta:
            errors.append(f"grok profile missing 'name' in frontmatter: {profile.name}")
        if "model" not in meta:
            errors.append(f"grok profile missing 'model' in frontmatter: {profile.name}")
            continue
        if meta["model"] not in GROK_MODEL_ALLOWLIST:
            errors.append(
                f"grok profile uses model '{meta['model']}' outside allowlist "
                f"{sorted(GROK_MODEL_ALLOWLIST)}: {profile.name}"
            )

    return errors


#: grok/agents profiles deliberately NOT registered in opencode.json, each
#: with a dated reason. This is a standing decision list, not a permanent
#: exemption: remove an entry when its profile is registered or retired.
GROK_CENSUS_ALLOWLIST: dict[str, str] = {
    # 2026-10-31 (MDU-45): MDU-40 removed the bare `research` agent from
    # opencode.json (deep-research replaced it); prompts/research.md and
    # grok/agents/research.md remain until an explicit retire-or-register
    # decision. Registering the agent or deleting both files retires this
    # entry.
    "research": "2026-10-31 (MDU-45): MDU-40 removed the opencode.json agent; files retained pending retire-or-register",
    "grok-horizon": "2026-12-29 (MDU-80): Grok-Code-only profile, no OpenCode row",
}


def validate_grok_registry_census(build_dir: Path) -> list[str]:
    """Every grok/agents profile needs a same-name opencode.json agent (MDU-45).

    One direction only: a Grok profile with no registry entry is a profile no
    OpenCode orchestrator can spawn, so it fails closed. opencode.json-only
    entries (deep-research, test-agent-mid) are legal and not checked. The
    check runs on the build tree in hand — the overlay build passes its
    MERGED config, so overlay-only profiles (grok-architect, grokestrator,
    grok-plan, ...) resolve against the merged registry and pass; the base
    tree is validated in isolation. Names come from frontmatter ``name``
    (falling back to the file stem).
    """
    errors: list[str] = []
    agents_dir = build_dir / "grok" / "agents"
    config_path = build_dir / "opencode.json"
    if not agents_dir.is_dir() or not config_path.is_file():
        return []  # already reported by validate_grok_agents / validate_opencode
    try:
        agents = load_json(config_path).get("agents") or {}
    except json.JSONDecodeError:
        return []  # already reported by validate_opencode
    for profile in sorted(agents_dir.glob("*.md")):
        meta = parse_frontmatter(profile.read_text(encoding="utf-8"))
        name = meta.get("name") or profile.stem
        if name in GROK_CENSUS_ALLOWLIST or name in agents:
            continue
        errors.append(
            f"grok registry census: profile '{name}' (grok/agents/{profile.name}) "
            "has no same-name agent in opencode.json — register it or add a "
            "GROK_CENSUS_ALLOWLIST entry with a dated reason "
            f"(current allowlist: {sorted(GROK_CENSUS_ALLOWLIST)})"
        )
    return errors


def validate_claude_agents(build_dir: Path) -> list[str]:
    errors: list[str] = []
    agents_dir = build_dir / "claude" / "agents"
    if not agents_dir.is_dir():
        return ["missing claude/agents/"]

    agent_files = sorted(agents_dir.glob("*.md"))
    if not agent_files:
        return ["no Claude agent definitions in claude/agents/"]

    for agent_file in agent_files:
        text = agent_file.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        if not meta:
            errors.append(f"claude agent missing YAML frontmatter: {agent_file.name}")
            continue
        if "name" not in meta:
            errors.append(f"claude agent missing 'name' in frontmatter: {agent_file.name}")
        if "description" not in meta:
            errors.append(
                f"claude agent missing 'description' in frontmatter: {agent_file.name}"
            )

    return errors


def validate_pi_package(build_dir: Path) -> list[str]:
    """Light checks for the generated pi package (MDU-56).

    Requires 21 prompt templates (20 role ports + ``roster``) under
    ``build_dir/pi/prompts/``, a ``package.json`` manifest, and frontmatter
    with non-empty ``description`` and ``argument-hint`` on every template.
    Byte-level pins (verbatim bodies, golden, parity coverage) live in tests.
    """
    pi_dir = build_dir / "pi"
    if not pi_dir.is_dir():
        # Synthetic build trees in unit tests carry no pi package; build.sh
        # always generates one, so absence is not itself an error here.
        return []
    if not (pi_dir / "package.json").is_file():
        return ["missing pi/package.json"]

    prompts_dir = pi_dir / "prompts"
    if not prompts_dir.is_dir():
        return ["missing pi/prompts/"]

    errors: list[str] = []
    prompt_files = sorted(prompts_dir.glob("*.md"))
    if len(prompt_files) != 21:
        errors.append(
            f"pi/prompts/ has {len(prompt_files)} templates, expected 21 "
            "(20 roles + roster)"
        )
    for prompt_file in prompt_files:
        meta = parse_frontmatter(prompt_file.read_text(encoding="utf-8"))
        if not meta:
            errors.append(
                f"pi prompt missing YAML frontmatter: prompts/{prompt_file.name}"
            )
            continue
        for key in ("description", "argument-hint"):
            if not meta.get(key):
                errors.append(
                    f"pi prompt missing '{key}' in frontmatter: "
                    f"prompts/{prompt_file.name}"
                )
    return errors


def validate_skills(build_dir: Path) -> list[str]:
    """Validate Agent Skills frontmatter in build_dir/skills/*/SKILL.md.

    Each skill directory must contain a SKILL.md with YAML frontmatter that
    declares a kebab-case ``name`` and a ``description``. Missing or broken
    files are flagged as errors.
    """
    errors: list[str] = []
    skills_dir = build_dir / "skills"
    if not skills_dir.is_dir():
        return []

    skill_dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir())
    if not skill_dirs:
        return []

    for skill_dir in skill_dirs:
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.is_file():
            errors.append(f"skill directory missing SKILL.md: {skill_dir.name}")
            continue
        text = skill_file.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
        if not meta:
            errors.append(f"skill missing YAML frontmatter: {skill_dir.name}")
            continue
        name = meta.get("name", "")
        if not name:
            errors.append(f"skill missing 'name' in frontmatter: {skill_dir.name}")
        elif not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            errors.append(
                f"skill name '{name}' is not kebab-case: {skill_dir.name}"
            )
        if "description" not in meta:
            errors.append(
                f"skill missing 'description' in frontmatter: {skill_dir.name}"
            )

    return errors


def validate_parity(build_dir: Path) -> list[str]:
    """Check that grok/agents mirrors stay behaviorally in sync with prompts.

    For each ``build_dir/prompts/<stem>.md``, every grok mirror listed in
    ``GROK_MIRRORS`` must contain the same key behavioral clauses: the
    structural markers ("Hard constraints", safety/step-limit wording) and the
    role-specific contract keywords from ``ROLE_KEYWORDS``. Checks are
    case-insensitive substring matches so shorter grok phrasing is tolerated.
    Returns a list of error strings; empty when every pair is consistent.
    """
    errors: list[str] = []
    prompts_dir = build_dir / "prompts"
    grok_dir = build_dir / "grok" / "agents"
    if not prompts_dir.is_dir() or not grok_dir.is_dir():
        return []

    for prompt_file in sorted(prompts_dir.glob("*.md")):
        stem = prompt_file.stem
        mirrors = GROK_MIRRORS.get(stem)
        if mirrors is None:
            continue
        canonical = prompt_file.read_text(encoding="utf-8").lower()
        for mirror_name in mirrors:
            mirror_path = grok_dir / mirror_name
            if not mirror_path.is_file():
                errors.append(
                    f"grok mirror grok/agents/{mirror_name} missing "
                    f"(expected for prompts/{prompt_file.name})"
                )
                continue
            mirror = mirror_path.read_text(encoding="utf-8").lower()
            errors.extend(
                _parity_clause_errors(
                    stem, canonical, mirror, mirror_name, prompt_file.name
                )
            )
    return errors


def _parity_clause_errors(
    stem: str,
    canonical: str,
    mirror: str,
    mirror_name: str,
    prompt_name: str,
) -> list[str]:
    """Compare one canonical prompt against one grok mirror, clause by clause."""
    errors: list[str] = []

    # Structural marker: "Hard constraints" section.
    _check_clause(
        errors,
        canonical,
        mirror,
        ("hard constraints",),
        "Hard constraints section",
        mirror_name,
        prompt_name,
    )

    # Structural marker: safety constraints / step-limit statement. The
    # canonical says "Step Limit"; grok mirrors say "Maximum of 50 loop steps".
    canonical_safety = (
        "safety constraints" in canonical
        or "step limit" in canonical
        or "loop steps" in canonical
    )
    mirror_safety = "safety constraints" in mirror or "loop steps" in mirror
    if canonical_safety and not mirror_safety:
        errors.append(
            f"grok mirror grok/agents/{mirror_name} missing "
            f"Step Limit statement present in prompts/{prompt_name}"
        )
    elif mirror_safety and not canonical_safety:
        errors.append(
            f"prompts/{prompt_name} missing "
            f"Step Limit statement present in grok/agents/{mirror_name}"
        )

    # Role-specific contract keywords.
    for clause in ROLE_KEYWORDS.get(stem, ()):
        _check_clause(
            errors,
            canonical,
            mirror,
            clause,
            "/".join(clause),
            mirror_name,
            prompt_name,
        )
    return errors


def _check_clause(
    errors: list[str],
    canonical: str,
    mirror: str,
    alternatives: tuple[str, ...],
    label: str,
    mirror_name: str,
    prompt_name: str,
) -> None:
    """Append a parity error when a clause is present in only one of the files."""
    in_canonical = any(alt in canonical for alt in alternatives)
    in_mirror = any(alt in mirror for alt in alternatives)
    if in_canonical and not in_mirror:
        errors.append(
            f"grok mirror grok/agents/{mirror_name} missing "
            f"{label} present in prompts/{prompt_name}"
        )
    elif in_mirror and not in_canonical:
        errors.append(
            f"prompts/{prompt_name} missing "
            f"{label} present in grok/agents/{mirror_name}"
        )


def validate_schema(
    build_dir: Path,
    schema_path: Path = SCHEMA_PATH,
    config_name: str = "opencode.json",
) -> tuple[list[str], bool]:
    """Validate a build config against schemas/opencode.schema.json.

    ``config_name`` selects the file under ``build_dir`` (default
    ``opencode.json``).

    Returns ``(errors, ran)``. When ``jsonschema`` is not installed the check
    is skipped with a warning (``ran=False``) so environments without the
    package still complete; CI installs jsonschema so the check always runs
    there. Schema violations are appended to ``errors`` like the other checks.
    """
    config_path = build_dir / config_name
    if not config_path.is_file():
        return [f"missing {config_name} for schema check"], True
    if not schema_path.is_file():
        return [f"opencode schema not found: {schema_path}"], True
    try:
        import jsonschema
    except ImportError:
        print(
            "  [warn]  jsonschema not installed; "
            f"skipping {config_name} schema check"
        )
        return [], False
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in schema {schema_path}: {exc}"], True
    errors: list[str] = []
    validator_cls = jsonschema.validators.validator_for(schema)
    for exc in validator_cls(schema).iter_errors(load_json(config_path)):
        where = f" at {list(exc.absolute_path)}" if exc.absolute_path else ""
        errors.append(f"{config_name} schema violation: {exc.message}{where}")
    return errors, True


#: Optional dated model exemptions (MDU-74 D4, mechanism added 2026-12-10).
#: The public base repo ships the loader with zero entries; an overlay build
#: copies its personal entries to ``<build_dir>/model-exemptions.json``. An
#: absent file leaves validation output byte-identical.
MODEL_EXEMPTIONS_FILE = "model-exemptions.json"
MODEL_EXEMPTION_KEYS = frozenset({"model", "date", "reason"})


def load_model_exemptions(build_dir: Path) -> tuple[set[str], list[str]]:
    """Load and strictly validate ``<build_dir>/model-exemptions.json``.

    Returns ``(exempt_models, errors)``. The file is optional: when absent the
    result is ``(set(), [])``, so base validation output is unchanged. Its top
    level is a JSON array of ``{"model", "date", "reason"}`` objects (a
    ``{"exemptions": [...]}`` wrapper is also accepted); every entry must carry
    exactly those keys with non-empty string values, and ``date`` must be
    ``YYYY-MM-DD``. Only an entry whose
    ``model`` equals an agent's model string EXACTLY — full-string equality,
    no globs, no case folding — exempts that agent.

    Fail closed: malformed JSON, a wrong shape, missing/extra/empty keys, or an
    entry that matches no agent model drops *every* exemption and returns
    errors. A bad file never silently passes.
    """
    path = build_dir / MODEL_EXEMPTIONS_FILE
    if not path.is_file():
        return set(), []
    prefix = f"{MODEL_EXEMPTIONS_FILE}:"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return set(), [f"{prefix} invalid JSON: {exc}"]
    if isinstance(data, dict) and set(data) == {"exemptions"}:
        data = data["exemptions"]
    if not isinstance(data, list):
        return set(), [f"{prefix} top level must be a JSON array of entries"]

    errors: list[str] = []
    exempt: set[str] = set()
    for index, entry in enumerate(data):
        where = f"{prefix} entry {index}"
        if not isinstance(entry, dict):
            errors.append(f"{where} is not an object")
            continue
        if set(entry) != MODEL_EXEMPTION_KEYS:
            errors.append(
                f"{where} must have exactly the keys "
                f"{sorted(MODEL_EXEMPTION_KEYS)}; found {sorted(entry)}"
            )
            continue
        bad_value = False
        for key in sorted(MODEL_EXEMPTION_KEYS):
            value = entry[key]
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{where} '{key}' must be a non-empty string")
                bad_value = True
        if not bad_value and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", entry["date"]):
            errors.append(
                f"{where} 'date' must be YYYY-MM-DD, found {entry['date']!r}"
            )
            bad_value = True
        if bad_value:
            continue
        exempt.add(entry["model"])

    if errors:
        return set(), errors

    config_path = build_dir / "opencode.json"
    if not config_path.is_file():
        return exempt, []
    try:
        used = {model for _, model in find_model_refs(config_path)}
    except json.JSONDecodeError:
        # The census and model-ref checks report the bad config themselves.
        return exempt, []
    for model in sorted(exempt - used):
        errors.append(
            f"{prefix} entry for model '{model}' matches no agent model "
            "(stale exemption)"
        )
    if errors:
        return set(), errors
    return exempt, []


def validate_model_refs(
    build_dir: Path,
    snapshot_path: Path,
    exempt_models: set[str] | None = None,
) -> list[str]:
    """Validate every agent model reference in build_dir/opencode.json.

    ``exempt_models`` carries the dated exact-match exemptions (MDU-74 D4).
    ``None`` loads ``<build_dir>/model-exemptions.json`` here, so direct callers
    stay fail-closed; ``main`` loads once and passes the validated set to both
    this check and the paid census.
    """
    errors: list[str] = []
    if exempt_models is None:
        exempt_models, errors = load_model_exemptions(build_dir)
    config_path = build_dir / "opencode.json"
    if not config_path.is_file():
        return errors + ["missing opencode.json for model registry check"]
    if not snapshot_path.is_file():
        return errors + [f"model registry snapshot not found: {snapshot_path}"]
    registry = load_registry(snapshot_path)
    refs = find_model_refs(config_path)
    return errors + check_models(registry, refs, exempt_models)


#: Providers that count as paid: the OpenCode Go subscription and the user's
#: xAI account. MDU-40 retires every free ``opencode/*`` row.
PAID_PROVIDER_PREFIXES = ("opencode-go/", "xai/")
#: Free-model tokens that must not appear anywhere in a shipped config, even in
#: prose that ``find_model_refs`` never looks at (descriptions, notes).
FREE_MODEL_TOKENS = re.compile(r"\bbig-pickle\b|[A-Za-z0-9][A-Za-z0-9._/-]*-free\b")


def validate_paid_census(
    build_dir: Path, exempt_models: set[str] | None = None
) -> list[str]:
    """Fail closed unless every agent in build_dir/opencode.json is paid (MDU-40).

    (a) every agent model starts with ``opencode-go/`` or ``xai/`` — there is
        no free tier left to fall back to — unless the model string has a dated
        exact-match exemption in ``<build_dir>/model-exemptions.json`` (MDU-74
        D4, 2026-12-10). Exemptions never relax (b) or (c), and never apply to
        the grok-xAI hard rule (``grok_xai_errors``);
    (b) the raw file text carries neither ``big-pickle`` nor a ``*-free`` model
        token, which catches description drift that a model scan would miss;
    (c) ``default_agent`` is present and names a declared agent.

    ``exempt_models`` ``None`` loads the exemption file here, so direct callers
    stay fail-closed; ``main`` loads once and passes the validated set.
    """
    config_path = build_dir / "opencode.json"
    if not config_path.is_file():
        return ["missing opencode.json for paid-census check"]
    try:
        config = load_json(config_path)
        text = config_path.read_text(encoding="utf-8")
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in opencode.json: {exc}"]

    errors: list[str] = []
    if exempt_models is None:
        exempt_models, load_errors = load_model_exemptions(build_dir)
        errors.extend(load_errors)

    agents = config.get("agents")
    if not isinstance(agents, dict) or not agents:
        return errors + ["opencode.json has no agents object (paid-only census)"]

    for agent, model in find_model_refs(config_path):
        if model.startswith(PAID_PROVIDER_PREFIXES) or model in exempt_models:
            continue
        errors.append(
            f"agent '{agent}' uses non-paid model '{model}' (paid-only census)"
        )

    for token in sorted(set(FREE_MODEL_TOKENS.findall(text))):
        errors.append(
            f"opencode.json still contains free-model token '{token}' "
            "(paid-only census)"
        )

    default_agent = config.get("default_agent")
    if default_agent is None:
        errors.append("opencode.json has no default_agent (paid-only census)")
    elif default_agent not in agents:
        errors.append(
            f"default_agent '{default_agent}' is not a declared agent "
            "(paid-only census)"
        )
    return errors


def print_live_drift(snapshot_path: Path) -> None:
    """Print snapshot-vs-live drift for `opencode models` (informational only)."""
    drift = check_live(snapshot_path)
    if not drift["cli_found"]:
        print("  [info]  `opencode` CLI not on PATH; skipping live model drift check")
        return
    print(
        f"  [info]  live model drift vs snapshot ({snapshot_path}): "
        f"{len(drift['removed'])} removed, {len(drift['added'])} added"
    )
    for model in drift["removed"]:
        print(f"          - removed from live: {model}")
    for model in drift["added"]:
        print(f"          - added in live: {model}")
    if drift["removed"] or drift["added"]:
        print(
            "  [info]  snapshot is stale. Refresh it with: "
            "`opencode models > config/model-registry.txt`"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate.py",
        description="Validate agent definition build output.",
    )
    parser.add_argument(
        "build_dir",
        nargs="?",
        default="build",
        help="build output directory (default: build)",
    )
    parser.add_argument(
        "--live-models",
        action="store_true",
        help="print live model drift vs the registry snapshot (informational)",
    )
    args = parser.parse_args(argv)

    build_dir = Path(args.build_dir).resolve()
    print(f"==> Validating build output: {build_dir}")

    errors: list[str] = []
    schema_ran = False

    # MDU-74 D4: load dated model exemptions once; malformed/stale files fail
    # closed and the validated set feeds both the census and the registry check.
    exempt_models, exemption_errors = load_model_exemptions(build_dir)
    errors.extend(exemption_errors)

    errors.extend(validate_opencode(build_dir))
    errors.extend(validate_grok_agents(build_dir))
    errors.extend(validate_grok_registry_census(build_dir))
    errors.extend(validate_claude_agents(build_dir))
    errors.extend(validate_pi_package(build_dir))
    errors.extend(validate_skills(build_dir))
    errors.extend(validate_parity(build_dir))
    errors.extend(validate_model_refs(build_dir, DEFAULT_SNAPSHOT, exempt_models))
    errors.extend(validate_paid_census(build_dir, exempt_models))
    schema_errors, schema_ran = validate_schema(build_dir)
    errors.extend(schema_errors)

    if errors:
        print("  [fail]  validation errors:")
        for err in errors:
            print(f"          - {err}")
        return 1

    agent_count = len(load_json(build_dir / "opencode.json").get("agents", {}))
    grok_count = len(list((build_dir / "grok" / "agents").glob("*.md")))
    claude_count = len(list((build_dir / "claude" / "agents").glob("*.md")))
    print(f"  [ok]    opencode.json: {agent_count} agents, all prompt refs resolved")
    if schema_ran:
        print("  [ok]    opencode.json: conforms to schemas/opencode.schema.json")
    print(f"  [ok]    grok/agents: {grok_count} profiles with valid frontmatter")
    census_profiles = list((build_dir / "grok" / "agents").glob("*.md"))
    census_total = len(census_profiles)
    census_allowlisted = 0
    for p in census_profiles:
        meta = parse_frontmatter(p.read_text(encoding="utf-8"))
        name = meta.get("name") or p.stem
        if name in GROK_CENSUS_ALLOWLIST:
            census_allowlisted += 1
    census_registered = census_total - census_allowlisted
    print(f"  [ok]    grok census: {census_registered}/{census_total} profiles registered "
          f"({census_allowlisted} allowlisted)")
    print(f"  [ok]    claude/agents: {claude_count} subagents with valid frontmatter")
    pi_prompts = list((build_dir / "pi" / "prompts").glob("*.md"))
    if pi_prompts:
        print(f"  [ok]    pi: {len(pi_prompts)} prompt templates with valid frontmatter")
    parity_pairs = sum(
        len(GROK_MIRRORS[stem])
        for stem in GROK_MIRRORS
        if (build_dir / "prompts" / f"{stem}.md").is_file()
    )
    print(f"  [ok]    parity: {parity_pairs} prompt↔grok pairs consistent")
    skills_dir = build_dir / "skills"
    skill_count = (
        len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.is_dir() else 0
    )
    print(f"  [ok]    skills: {skill_count} valid skill(s)")
    print(
        f"  [ok]    model refs: all agent models present in registry "
        f"({DEFAULT_SNAPSHOT})"
    )
    print(f"  [ok]    paid census: all {agent_count} agent models are paid")

    if args.live_models:
        print_live_drift(DEFAULT_SNAPSHOT)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())