"""The release workflow (.github/workflows/release.yml) publishes by trusted publishing alone, to TestPyPI first and
to PyPI only after a clean install from TestPyPI passes.

Held here: no stored secret is read, the run's own token (OWN_TOKEN) being none; only a release's CalVer tag
starts it; the jobs run build, TestPyPI, the install from TestPyPI, PyPI, the GitHub Release, each needing the one
before, so a publish that fails makes no Release (RELEASE: Zenodo archives a Release, not a tag), and the Release job
alone may write the repository's contents; each publishing job alone may ask for an OpenID Connect
token, in its own environment, whose names the trusted publishers on PyPI and TestPyPI are configured with
(TRUSTED); the package is built and proven by the make targets a contributor runs, with the job's own npm; the
build reads the release's notes from its section of CHANGELOG.md (NOTES, tests/changelog.py), before anything is
published, and the Release takes them as its notes. Each check is seen failing on a plant in a copy of the workflow.
"""

import re
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
CHAIN = ["build", "testpypi", "testpypi-install", "pypi", "github-release"]
RELEASE = "github-release"  # makes the tag a GitHub Release once PyPI has the package
TRUSTED = {"testpypi": "https://test.pypi.org/legacy/", "pypi": None}  # job and environment name: upload URL
PUBLISH = "pypa/gh-action-pypi-publish@release/v1"
NOTES = "release-notes.md"  # the release's section of CHANGELOG.md, which the build writes and the Release reads
NOTES_ARTIFACT = "notes"
# Public releases' tags, their CalVer versions, unpadded as PEP 440 normalizes a version, so the tag is the version PyPI shows.
RELEASE_TAGS = ["2026.12.1.1", "2026.1.9.2", "2026.10.31.1", "2027.2.28.12"]
NOT_RELEASE_TAGS = ["v0.2.0",  # a SemVer tag, not a release's CalVer one
                    "2026.12.01.1", "2026.01.1.1"]  # a padded month or day, which PyPI would show unpadded
GITHUB_ONLY = re.compile(r"[?+!]")  # what GitHub's filter patterns mean otherwise than fnmatch's
# The token GitHub makes for the run itself, given to a step as GH_TOKEN, is no stored secret: it lasts the run
# and holds the job's own permissions.
OWN_TOKEN = re.compile(r"\bGH_TOKEN:\s*\$\{\{\s*github\.token\s*\}\}")


def problems(text: str) -> list[str]:
    found = []
    lines = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    if re.search(r"secrets\.|password\s*:|(?<!id-)token\s*:", OWN_TOKEN.sub("", lines), re.IGNORECASE):
        found.append("it reads a stored secret")
    flow: dict[Any, Any] = yaml.safe_load(text)
    trigger = flow.get(True) or flow.get("on")  # YAML 1.1 reads the key `on` as true
    tags = trigger.get("push", {}).get("tags", []) if isinstance(trigger, dict) else []
    if set(trigger) != {"push"} or set(trigger["push"]) != {"tags"} or not tags:
        found.append("it starts on something other than a pushed tag")
    elif any(GITHUB_ONLY.search(t) for t in tags):
        found.append("its tag pattern uses a character GitHub reads otherwise than fnmatch")
    elif not (all(any(fnmatchcase(tag, t) for t in tags) for tag in RELEASE_TAGS)
              and not any(fnmatchcase(tag, t) for tag in NOT_RELEASE_TAGS for t in tags)):
        found.append("its tag pattern is not the public release tag's")
    if flow.get("permissions") != {"contents": "read"}:
        found.append("the workflow's own permissions are more than contents: read")
    jobs = flow.get("jobs", {})
    if list(jobs) != CHAIN:
        found.append(f"its jobs are {list(jobs)}, not {CHAIN}")
    for before, job in zip(CHAIN, CHAIN[1:]):
        if jobs.get(job, {}).get("needs") != before:
            found.append(f"{job} does not need {before}")
    for name, job in jobs.items():
        writes = job.get("permissions", {}).get("contents") == "write"
        if writes != (name == RELEASE):
            found.append(f"{name} {'writes' if writes else 'does not write'} the repository's contents")
        asks = job.get("permissions", {}).get("id-token") == "write"
        if asks != (name in TRUSTED):
            found.append(f"{name} {'asks' if asks else 'does not ask'} for an OpenID Connect token")
        if name in TRUSTED:
            if job.get("environment", {}).get("name") != name:
                found.append(f"{name} does not run in its environment, {name}")
            publish = [s for s in job.get("steps", []) if s.get("uses") == PUBLISH]
            if len(publish) != 1 or publish[0].get("with", {}).get("repository-url") != TRUSTED[name]:
                found.append(f"{name} does not upload once to its index")
    runs = " ".join(s.get("run", "") for s in jobs.get("build", {}).get("steps", []))
    if "make package" not in runs or "make clean-install" not in runs:
        found.append("build does not run make package and make clean-install")
    elif not re.search(r"make package\b.*\bNPM=npm\b", runs):
        found.append("build's make package runs npm through the conda environment, which the job does not have")
    built = jobs.get("build", {}).get("steps", [])
    if not any(re.fullmatch(rf'python tests/changelog\.py "\$\{{GITHUB_REF_NAME\}}" > {re.escape(NOTES)}',
                            str(s.get("run", "")).strip()) for s in built):
        found.append("build does not read the release's notes from CHANGELOG.md")
    if not any(s.get("uses", "").startswith("actions/upload-artifact@") and s.get("with", {}).get("name") == NOTES_ARTIFACT
               and s.get("with", {}).get("path") == NOTES for s in built):
        found.append("build does not keep the release's notes for the Release")
    installs = " ".join(s.get("run", "") for s in jobs.get("testpypi-install", {}).get("steps", []))
    if "tests/check_install.py --index https://test.pypi.org/simple/" not in installs:
        found.append("testpypi-install does not install the release from TestPyPI")
    made = " ".join(s.get("run", "") for s in jobs.get(RELEASE, {}).get("steps", []))
    if not re.search(r'gh release create "\$\{GITHUB_REF_NAME\}" .*--verify-tag', made):
        found.append(f"{RELEASE} does not make the pushed tag a Release")
    elif re.search(r"--(?:draft|prerelease)\b", made):
        found.append(f"{RELEASE} makes a draft or a prerelease, which Zenodo does not archive")
    elif not re.search(rf"--notes-file {re.escape(NOTES)}\s*$", made) or re.search(r"--notes\b(?!-file)", made):
        found.append(f"{RELEASE}'s notes are not the release's section of CHANGELOG.md")
    if not any(s.get("uses", "").startswith("actions/download-artifact@") and s.get("with", {}).get("name") == NOTES_ARTIFACT
               for s in jobs.get(RELEASE, {}).get("steps", [])):
        found.append(f"{RELEASE} does not fetch the release's notes")
    return found


def test_the_workflow_holds() -> None:
    assert problems(WORKFLOW.read_text()) == []


def test_the_runs_own_token_is_no_stored_secret() -> None:
    text = WORKFLOW.read_text().replace("  pypi:\n", "  pypi:\n    env:\n      GH_TOKEN: ${{ github.token }}\n", 1)
    assert problems(text) == []


PLANTS = {
    "a stored token given as the run's own": ("  pypi:\n", "  pypi:\n    env:\n      GH_TOKEN: ${{ secrets.TOKEN }}\n"),
    "a token written out": ("  pypi:\n", "  pypi:\n    env:\n      GH_TOKEN: ghp_x\n"),
    "a stored token": ("          repository-url: https://test.pypi.org/legacy/\n",
                       "          repository-url: https://test.pypi.org/legacy/\n          password: ${{ secrets.TOKEN }}\n"),
    "PyPI before the TestPyPI install": ("    needs: testpypi-install\n", "    needs: testpypi\n"),
    "a token for the build": ("  build:\n    name: build the package\n    runs-on: ubuntu-latest\n",
                              "  build:\n    name: build the package\n    runs-on: ubuntu-latest\n"
                              "    permissions:\n      id-token: write\n"),
    "another environment": ("      name: pypi\n", "      name: release\n"),
    "a branch trigger": ("  push:\n    tags:\n", "  push:\n    branches: [main]\n    tags:\n"),
    "the private tag form": ('      - "[0-9][0-9][0-9][0-9].[1-9].[1-9].*"\n', '      - "v*"\n'),
    "the padded form": ('      - "[0-9][0-9][0-9][0-9].1[0-2].[1-3][0-9].*"\n',
                        '      - "[0-9][0-9][0-9][0-9].[0-9][0-9].[0-9][0-9].*"\n'),
    "a one-or-more mark": ('      - "[0-9][0-9][0-9][0-9].[1-9].[1-9].*"\n', '      - "[0-9]+.[1-9].[1-9].*"\n'),
    "a Release before PyPI": ("    needs: pypi\n", "    needs: testpypi-install\n"),
    "a Release that may publish": ("      contents: write\n", "      contents: write\n      id-token: write\n"),
    "a draft Release": ("--verify-tag", "--verify-tag --draft"),
    "no Release": ('gh release create "${GITHUB_REF_NAME}"', "echo"),
    "write access for the build": ("  build:\n    name: build the package\n    runs-on: ubuntu-latest\n",
                                   "  build:\n    name: build the package\n    runs-on: ubuntu-latest\n"
                                   "    permissions:\n      contents: write\n"),
    "no clean install": ("      - run: make clean-install PYTHON=python\n", ""),
    "npm from conda": ("      - run: make package PYTHON=python NPM=npm\n", "      - run: make package PYTHON=python\n"),
    "no notes read": ('        run: python tests/changelog.py "${GITHUB_REF_NAME}" > release-notes.md\n',
                      '        run: echo > release-notes.md\n'),
    "the notes not kept": ("          name: notes\n          path: release-notes.md\n",
                           "          name: notes\n          path: other.md\n"),
    "notes written in the workflow": ("            --notes-file release-notes.md\n",
                                      '            --notes "CranePM ${GITHUB_REF_NAME}"\n'),
    "the notes not fetched": ("      - uses: actions/download-artifact@v4\n        with:\n          name: notes\n", ""),
}


@pytest.mark.parametrize("plant", PLANTS)
def test_a_planted_fault_is_found(plant: str) -> None:
    old, new = PLANTS[plant]
    text = WORKFLOW.read_text()
    assert old in text
    assert problems(text.replace(old, new, 1)) != []
