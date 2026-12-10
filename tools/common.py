"""Helpers shared by the submission tools."""
import base64
import json
import subprocess
import sys
from pathlib import Path

ORG = "large-road-damage-datalake"
# Marks a repository as published from here, so publishing never overwrites any other repository.
MARKER = ".lrddb-submission"


def load_official_checks(template_dir):
    """The checks come from the official template checkout, never from a submission."""
    sys.path.insert(0, str(Path(template_dir).resolve() / "scripts"))
    import submission_checks

    return submission_checks


def _api(path):
    """The GitHub API response for a path, or None when it does not exist (or is an empty repository)."""
    result = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8")
    if result.returncode == 0:
        return json.loads(result.stdout)
    if "HTTP 404" in result.stderr or "HTTP 409" in result.stderr:
        return None
    raise RuntimeError(f"GitHub lookup failed for {path}: {result.stderr.strip()}")


def repo_state(dataset_id):
    """
    ('free' | 'empty' | 'submission' | 'taken', marker text).
    'submission' means published from here; 'taken' is any other repository.
    """
    if _api(f"repos/{ORG}/{dataset_id}") is None:
        return "free", ""
    marker = _api(f"repos/{ORG}/{dataset_id}/contents/{MARKER}")
    if marker is not None:
        return "submission", base64.b64decode(marker["content"]).decode("utf-8")
    if _api(f"repos/{ORG}/{dataset_id}/commits?per_page=1") is None:
        return "empty", ""
    return "taken", ""


def one_line(text):
    """Submitted names reach the log, where a line break could smuggle in a workflow command."""
    return " ".join(str(text).split())
