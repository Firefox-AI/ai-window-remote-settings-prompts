import pytest
import json
import subprocess
from pathlib import Path
import os
import datetime
import tomllib

PROMPTS_DIR = Path(__file__).parent / "prompts"
THIS_BRANCH = os.environ.get("THIS_BRANCH", "prod")
LIFECYCLE_FILE = "lifecycle.toml"


def _lifecycle_files():
    yield from PROMPTS_DIR.glob(f"*/{LIFECYCLE_FILE}")
    yield from (PROMPTS_DIR.parent / "prompts_v2" / "features").glob(f"*/{LIFECYCLE_FILE}")


def test_lifecycle_files():
    """Test that lifecycle.toml files have the required fields"""
    for path in _lifecycle_files():
        with open(path, "rb") as f:
            data = tomllib.load(f)

        assert isinstance(
            data.get("deprecated_on"), datetime.date
        ), f"{path}: deprecated_on must be a date (YYYY-MM-DD)"
        assert data.get("reason"), f"{path}: reason must be set"
        assert isinstance(
            data.get("replaced_by"), str
        ), f'{path}: replaced_by must be a string ("" if removed outright)'
        if data["replaced_by"]:
            assert (
                data["replaced_by"] != path.parent.name
            ), f"{path}: a feature cannot replace itself"
        assert (
            isinstance(data.get("last_firefox"), int) and data["last_firefox"] >= 0
        ), f"{path}: last_firefox must be a release number (0 = never shipped)"

        for entry in data.get("maintenance", []):
            assert isinstance(
                entry.get("date"), datetime.date
            ), f"{path}: each [[maintenance]] entry needs a date"
            assert entry.get("change"), f"{path}: each [[maintenance]] entry needs a change"


def test_deprecated_feature_changes_are_logged():
    """Test that changes to a deprecated feature append a [[maintenance]] entry to its lifecycle.toml"""
    result = subprocess.run(
        ["git", "diff", "--name-only", THIS_BRANCH],
        cwd=PROMPTS_DIR.parent,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        pytest.skip(f"Git diff failed: {result.stderr}")

    changed_features = set()
    for file_path in result.stdout.split():
        # The feature folder a changed path belongs to, e.g. 'prompts/title-generation'
        parts = Path(file_path).parts
        if len(parts) >= 3 and parts[0] == "prompts":
            feature_dir = Path(*parts[:2])
        elif len(parts) >= 4 and parts[:2] == ("prompts_v2", "features"):
            feature_dir = Path(*parts[:3])
        else:
            continue
        if Path(file_path) != feature_dir / LIFECYCLE_FILE:
            changed_features.add(feature_dir)

    if not changed_features:
        pytest.skip(f"No prompt changes compared to {THIS_BRANCH} branch")

    for feature_dir in sorted(changed_features):
        lifecycle_path = feature_dir / LIFECYCLE_FILE

        result = subprocess.run(
            ["git", "show", f"{THIS_BRANCH}:{lifecycle_path.as_posix()}"],
            cwd=PROMPTS_DIR.parent,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            continue
        old_entries = tomllib.loads(result.stdout).get("maintenance", [])

        current_path = PROMPTS_DIR.parent / lifecycle_path
        if not current_path.exists():
            continue
        with open(current_path, "rb") as f:
            new_entries = tomllib.load(f).get("maintenance", [])

        assert len(new_entries) > len(old_entries), (
            f"{feature_dir} is deprecated: only keep-alive changes are allowed, and each one needs a new "
            f"[[maintenance]] entry (date and change) in {lifecycle_path}"
        )


def test_directory_structure():
    """Test that prompts directory has correct structure: feature/version/files"""
    assert PROMPTS_DIR.exists(), f"Prompts directory does not exist: {PROMPTS_DIR}"

    for feature_dir in PROMPTS_DIR.iterdir():
        assert (
            feature_dir.is_dir()
        ), f"{PROMPTS_DIR} contains non-directory file: {feature_dir}"

        for major_version_dir in feature_dir.iterdir():
            if major_version_dir.name == LIFECYCLE_FILE:
                continue
            assert (
                major_version_dir.is_dir()
            ), f"{feature_dir} contains non-directory file: {major_version_dir}"

            # Check that version directories follow naming convention (e.g., v1, v2)
            assert major_version_dir.name.startswith(
                "v"
            ), f"Version directory should start with 'v': {major_version_dir.name}"


def test_paired_files_exist():
    """Test that each model has both .json and .md files"""
    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            files_by_stem = {}
            for f in major_version_dir.iterdir():
                if f.is_file():
                    files_by_stem.setdefault(f.stem, []).append(f.suffix)

            # Each model should have both .json and .md
            for model_name, suffixes in files_by_stem.items():
                assert (
                    ".json" in suffixes
                ), f"Missing .json file for {model_name} in {major_version_dir}"
                assert (
                    ".md" in suffixes
                ), f"Missing .md file for {model_name} in {major_version_dir}"
                assert (
                    len(suffixes) == 2
                ), f"Unexpected files for {model_name} in {major_version_dir}: {suffixes}"


def test_json_files_valid():
    """Test that all JSON files are valid and parseable"""
    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            for fi in major_version_dir.iterdir():
                if fi.suffix != ".json":
                    continue

                try:
                    with open(fi, "r") as f:
                        data = json.load(f)
                    assert isinstance(
                        data, dict
                    ), f"JSON file should contain an object: {fi}"
                except json.JSONDecodeError as e:
                    pytest.fail(f"Invalid JSON in {fi}: {e}")
                except Exception as e:
                    pytest.fail(f"Error reading {fi}: {e}")


def test_json_required_fields():
    """Test that all JSON files contain required fields"""
    required_fields = [
        "feature",
        "version",
        "model",
        "is_default",
        "parameters",
        "additional_components",
    ]

    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            for fi in major_version_dir.iterdir():
                if fi.suffix != ".json":
                    continue

                with open(fi, "r") as f:
                    data = json.load(f)

                for field in required_fields:
                    assert field in data, f"Missing required field '{field}' in {fi}"

                # Validate field types
                assert isinstance(
                    data["feature"], str
                ), f"'feature' must be a string in {fi}"
                assert isinstance(
                    data["version"], str
                ), f"'version' must be a string in {fi}"
                assert isinstance(
                    data["model"], str
                ), f"'model' must be a string in {fi}"
                assert isinstance(
                    data["is_default"], bool
                ), f"'is_default' must be a boolean in {fi}"
                assert isinstance(
                    data["parameters"], dict
                ), f"'parameters' must be an object in {fi}"
                assert isinstance(
                    data["additional_components"], list
                ), f"'additional_components' must be an array in {fi}"


def test_feature_name_matches_directory():
    """Test that the feature field in JSON matches the directory name"""
    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            for fi in major_version_dir.iterdir():
                if fi.suffix != ".json":
                    continue

                with open(fi, "r") as f:
                    data = json.load(f)

                assert (
                    data["feature"] == feature_dir.name
                ), f"Feature name '{data['feature']}' doesn't match directory '{feature_dir.name}' in {fi}"


def test_markdown_files_not_empty():
    """Test that all .md files have content"""
    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            for fi in major_version_dir.iterdir():
                if fi.suffix != ".md":
                    continue

                content = fi.read_text().strip()
                assert len(content) > 0, f"Markdown file is empty: {fi}"


def test_version_changed_from_main():
    """Test that version is different from main branch when files change"""
    try:
        # Get the default branch name 
        result = subprocess.run(
            ["git", "rev-parse", "--verify", THIS_BRANCH],
            cwd=PROMPTS_DIR.parent,
            capture_output=True,
            text=True,
        )

        # Get list of changed files compared to base branch
        result = subprocess.run(
            ["git", "diff", "--name-only", THIS_BRANCH],
            cwd=PROMPTS_DIR.parent,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            pytest.skip(f"Git diff failed: {result.stderr}")

        changed_files = (
            result.stdout.strip().split("\n") if result.stdout.strip() else []
        )

        if not changed_files or changed_files == [""]:
            pytest.skip(f"No changed files compared to {THIS_BRANCH} branch")

        # Group changed files by their base name (without extension)
        prompts_changed = {}
        for file_path in changed_files:
            if not file_path.startswith("prompts/"):
                continue

            path = Path(file_path)
            if path.suffix in [".md", ".json"]:
                key = str(path.parent / path.stem)
                if key not in prompts_changed:
                    prompts_changed[key] = {"md": False, "json": False}
                if path.suffix == ".md":
                    prompts_changed[key]["md"] = True
                elif path.suffix == ".json":
                    prompts_changed[key]["json"] = True

        # For each changed file, verify the version is different from main
        for base_path, changes in prompts_changed.items():
            json_path = PROMPTS_DIR.parent / f"{base_path}.json"

            if changes["md"] or changes["json"]:
                # At least one file changed, verify JSON also changed
                assert changes[
                    "json"
                ], f"File {base_path}.md changed but {base_path}.json was not updated"

                # Get the version from main branch
                try:
                    result = subprocess.run(
                        ["git", "show", f"{THIS_BRANCH}:{base_path}.json"],
                        cwd=PROMPTS_DIR.parent,
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    old_data = json.loads(result.stdout)
                    old_version = old_data.get("version")
                except subprocess.CalledProcessError:
                    # File is new in this branch, no version to compare - this is OK
                    continue

                # Get the current version
                with open(json_path, "r") as f:
                    new_data = json.load(f)
                    new_version = new_data.get("version")

                # Only validate version change if the file existed in main
                if old_version is not None:
                    assert (
                        new_version is not None
                    ), f"Version missing in current branch for {base_path}.json"
                    assert (
                        old_version != new_version
                    ), f"Version unchanged from main branch in {base_path}.json: {old_version}"

    except subprocess.CalledProcessError as e:
        pytest.skip(f"Git command failed: {e.cmd} - {e.stderr}")


def test_unique_model_choice_id_per_feature_version():
    """Test that model_choice_id is unique within each feature/major version directory."""
    for major_version_dir in (PROMPTS_DIR / "chat").iterdir():
        if not major_version_dir.is_dir():
            continue

        seen_ids = {}
        for fi in major_version_dir.iterdir():
            if fi.suffix != ".json":
                continue

            with open(fi, "r") as f:
                data = json.load(f)

            choice_id = data.get("model_choice_id")
            if choice_id is None:
                continue
            
            choice_id = str(choice_id) # converting to string to catch int / str collisions
            assert choice_id not in seen_ids, (
                f"Duplicate model_choice_id '{choice_id}' in "
                f"chat/{major_version_dir.name}: "
                f"{seen_ids.get(choice_id)} and {fi.name}"
            )
            seen_ids[choice_id] = fi.name
            

def test_only_one_model_default_per_feature_version():
    """Test that only one model is set as default per feature & major version combination."""
    for feature_dir in PROMPTS_DIR.iterdir():
        if not feature_dir.is_dir():
            continue

        for major_version_dir in feature_dir.iterdir():
            if not major_version_dir.is_dir():
                continue

            # Collect all models and their is_default status for this feature/version combo
            default_models = []
            all_models = []

            for file in major_version_dir.iterdir():
                if file.suffix != ".json":
                    continue

                with open(file, "r") as f:
                    data = json.load(f)

                model_name = data.get("model", file.stem)
                all_models.append(model_name)

                if data.get("is_default") == True:
                    default_models.append(model_name)

            # verify only one model is marked true by default
            feature_version_key = f"{feature_dir.name}/{major_version_dir.name}"

            assert len(default_models) == 1, (
                f"Expected exactly 1 default model for {feature_version_key}, "
                f"but found {len(default_models)}: {default_models}. "
                f"Available models: {all_models}"
            )
