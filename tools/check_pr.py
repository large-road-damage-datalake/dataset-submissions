#!/usr/bin/env python3
"""Check a pull request that adds or updates datasets. The submitted files are only read.

Usage: python tools/check_pr.py --template <template checkout> --head <PR checkout> --base <base sha>
"""
import argparse
import os
import subprocess
from pathlib import Path

from common import load_official_checks, one_line, repo_state

# Generated beside a package but never published; they record folders on the contributor's computer.
PRIVATE_FILES = ("stats/stats.json", "local.env", "config.yaml")


def changed_files(head_dir, base):
    """(status, path) of every file the pull request changes."""
    output = subprocess.run(
        ["git", "-C", str(head_dir), "diff", "--name-status", "--no-renames", "-z", f"{base}...HEAD"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout.split("\0")
    return list(zip(output[0::2], output[1::2]))


def check_pull_request(checks, head_dir, changes, lookup=repo_state):
    """Return (errors, notes) for the pull request."""
    head_dir = Path(head_dir)
    errors, notes, ids = [], [], set()
    outside = [path for _, path in changes if not (path.startswith("submissions/") and path.count("/") >= 2)]
    if outside:
        errors.append(
            "a submission may only add or change files inside submissions/<dataset_id>/, "
            f"not: {', '.join(outside[:5])}"
        )
    for status, path in changes:
        if path in outside:
            continue
        _, dataset_id, inner = path.split("/", 2)
        ids.add(dataset_id)
        if status != "D" and inner in PRIVATE_FILES:
            errors.append(f"{path}: remove this file, it holds folder paths from your computer")
    if not ids and not errors:
        errors.append("no dataset found under submissions/")

    for dataset_id in sorted(ids):
        folder = head_dir / "submissions" / dataset_id
        if folder.is_symlink() or folder.parent.is_symlink():
            errors.append(f"{dataset_id}: the submission folder must be a real folder, not a link")
            continue
        if not folder.is_dir():
            errors.append(f"{dataset_id}: removing a dataset is done by a maintainer")
            continue
        errors += [f"{dataset_id}: {error}" for error in checks.check_submission(folder)]
        if checks.DATASET_ID.match(dataset_id):
            state, _ = lookup(dataset_id)
            if state == "taken":
                errors.append(f"{dataset_id}: this name is already used; choose another dataset_id")
            elif state == "submission":
                notes.append(
                    f"{dataset_id} is already published and this changes it. "
                    "Check that the author of this pull request may do so."
                )
            else:
                notes.append(f"{dataset_id} is a new dataset.")
    return errors, notes


def report(errors, notes):
    lines = ["## Submission checks", ""]
    lines += [f"- {one_line(note)}" for note in notes]
    if errors:
        lines += ["", "**Failed.** Please fix:", ""] + [f"- {one_line(error)}" for error in errors[:50]]
    else:
        lines += ["", "**Passed.** A maintainer still reviews the licence, download link, countries and samples."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--base", required=True)
    args = parser.parse_args()

    checks = load_official_checks(args.template)
    errors, notes = check_pull_request(checks, args.head, changed_files(args.head, args.base))
    text = report(errors, notes)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            summary.write(text)
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
