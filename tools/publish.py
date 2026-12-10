#!/usr/bin/env python3
"""Publish merged submissions: one public repository per dataset in the organisation.

A dataset repository gets the package files from its submission and the scripts from the official
template. Unchanged submissions are skipped, so running this again is always safe.

Usage: python tools/publish.py --template <template checkout> --repo <this repository>
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from common import MARKER, ORG, load_official_checks, one_line, repo_state

BOT_NAME = "github-actions[bot]"
BOT_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"


def remote_url(dataset_id):
    return f"https://github.com/{ORG}/{dataset_id}.git"


def create_repo(dataset_id):
    subprocess.run(["gh", "repo", "create", f"{ORG}/{dataset_id}", "--public"], check=True)


def _git(folder, *args):
    return subprocess.run(
        ["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.strip()


def assemble(checks, template_dir, submission, destination, tree):
    """Fill `destination` with the repository content of one dataset."""
    template_dir, submission, destination = Path(template_dir), Path(submission).resolve(), Path(destination)
    for name in checks.OFFICIAL:
        source = template_dir / name
        if name == ".git" or not source.exists():
            continue
        if source.is_dir():
            shutil.copytree(source, destination / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copyfile(source, destination / name)
    files, _ = checks.publishable_files(submission)
    for path in files:
        target = destination / path.relative_to(submission)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (destination / MARKER).write_text(
        f"Published from {ORG}/dataset-submissions. Change this dataset there.\nsubmission-tree: {tree}\n",
        encoding="utf-8",
    )


def publish(checks, template_dir, submission, tree, lookup=repo_state, create=create_repo, url=remote_url):
    """Publish one submission and return what happened."""
    dataset_id = submission.name
    if not checks.DATASET_ID.match(dataset_id):
        raise ValueError("not a valid dataset_id")
    state, marker = lookup(dataset_id)
    if state == "submission" and f"submission-tree: {tree}" in marker:
        return "unchanged"
    if state == "taken":
        raise ValueError("a repository with this name exists and was not published from here")
    errors = checks.check_submission(submission)
    if errors:
        raise ValueError("fails the submission checks: " + "; ".join(errors[:5]))

    name = json.loads((submission / "METADATA.json").read_text(encoding="utf-8-sig"))["basic_info"]["name"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
        work = Path(temporary) / dataset_id
        if state == "submission":
            subprocess.run(["git", "clone", "--quiet", url(dataset_id), str(work)], check=True)
            _git(work, "rm", "-r", "-q", "--ignore-unmatch", ".")
            work.mkdir(exist_ok=True)
        else:
            if state == "free":
                create(dataset_id)
            work.mkdir()
            _git(work, "init", "--quiet", "--initial-branch=main")
            _git(work, "remote", "add", "origin", url(dataset_id))
        assemble(checks, template_dir, submission, work, tree)
        _git(work, "config", "user.name", BOT_NAME)
        _git(work, "config", "user.email", BOT_EMAIL)
        _git(work, "add", "-A")
        verb = "Update" if state == "submission" else "Add"
        _git(work, "commit", "--quiet", "-m", f"{verb} {one_line(name)} dataset")
        _git(work, "push", "--quiet", "origin", "main")
    return "updated" if state == "submission" else "published"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--repo", default=".", help="Checkout of this repository")
    args = parser.parse_args()

    checks = load_official_checks(args.template)
    root = Path(args.repo).resolve()
    submissions = root / "submissions"
    failed = []
    for submission in sorted(p for p in submissions.iterdir() if p.is_dir() and not p.is_symlink()):
        relative = f"submissions/{submission.name}"
        try:
            outcome = publish(checks, args.template, submission, _git(root, "rev-parse", f"HEAD:{relative}"))
            print(f"{one_line(submission.name)}: {outcome}")
        except (ValueError, RuntimeError, OSError, KeyError, subprocess.CalledProcessError) as error:
            failed.append(submission.name)
            detail = getattr(error, "stderr", None) or error
            print(f"{one_line(submission.name)}: NOT published: {one_line(detail)}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
