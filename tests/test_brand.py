"""The brand guard: every brand string equals its value in brand/README.md, the public brand guide that
ships with this test, and the old name cpm appears nowhere but the import alias and the allowances below.

The placements are the ones the brand's placement table names: the browser tab title and icon, the
dashboard header's name, mark and link to the manual, the description fields, the package's documentation
URL, the citation's title, description, website and repository (CITATION.cff), the console script, the conda environment, the
Python and frontend package names, the place marker, the manual's project name, logo and favicon, the
README's lockup, the tagline under it and on the manual's front page, the README's link to the manual, the brand colours' tokens and, where
a release tool is present, the public repository it publishes to. The brand colours
mark the brand alone: no frontend source but the token files names one's token, or gold. The old name is searched as a word, in
lowercase, in the path and text of each file the guard reads (`scope`): every public file, as the
repository's public copy holds it (`public_copy.public_files`, as the scans read it), and, in a repository
that keeps files private, every private file outside docs/, the ones agents follow, while private records
under docs/ may quote the old names they record. In a repository that keeps nothing private, it reads
every file. Uppercase CPM is the critical path method and is no name of the tool. An allowance allows only
the text its pattern matches, never the rest of the line it stands on, and a line is read with its JSON
escapes decoded, so an escape hides no name from it. Each check runs on this repository and, with a planted stray name,
on a scratch copy.

Every check reads the tracked files (`public_copy.tracked`), so the fast tier checks what a commit stages
and an untracked folder, such as a cache of bytecode left by a rename, is no part of the brand.
"""

import json
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

from cranepm import TECHNICAL_NAME
from cranepm.cli.places import MARKER
from public_copy import CONFIG, git_env, public_files, tracked

ROOT = Path(__file__).resolve().parents[1]
THIS = Path(__file__).relative_to(ROOT).as_posix()  # this file, which spells what it allows and plants
GUIDE = Path("brand") / "README.md"
OLD_NAME = re.compile(r"(?<![A-Za-z0-9])cpm(?![A-Za-z0-9])")
OLD_DISPLAY_NAMES = ("PM Dashboard",)  # the dashboard's interim title before the name was applied
OLD_NAMES = re.compile("|".join([OLD_NAME.pattern, *map(re.escape, OLD_DISPLAY_NAMES)]))
ESCAPE = re.compile(r"\\u([0-9A-Fa-f]{4})")  # a JSON escape, such as the one that hid the old name's first letter
RECORDS = "docs/"  # where private records live, in a repository whose config keeps docs/ private

# Where the old name may stand, each entry the file it is allowed in (None: any file), a pattern whose
# matches in a line (or a path) allow the hits inside them and no other hit on that line, and why.
# Everything else that names cpm is a stray.
ALLOWED: list[tuple[str | None, re.Pattern[str], str]] = [
    (None, re.compile(re.escape("import cranepm as cpm")), "the alias BRAND keeps (brand/README.md, Technical name)"),
    # The place marker's old name, read where the current one is absent, until no place holds it.
    ("src/cranepm/cli/places.py", re.compile(re.escape('OLD_MARKER = ".cpm"')), "the old marker read"),
    ("src/cranepm/cli/places.py", re.compile(re.escape("its old name, `.cpm` (OLD_MARKER)")), "its docstring"),
    ("src/cranepm/cli/onboard.py", re.compile(re.escape("old name, `.cpm`, is moved to it")), "onboarding moves it"),
    # What the hooks and the agent line said under the old name, kept so onboarding and install-hook
    # recognise and rewrite them in every repository set up before the rename; permanent, like every
    # earlier form they keep.
    ("src/cranepm/cli/onboard.py", re.compile(re.escape('("# installed by cpm onboard",)')), "an earlier hook marker"),
    ("src/cranepm/cli/hook.py", re.compile(re.escape('("# installed by cpm install-hook",)')), "an earlier hook marker"),
    ("src/cranepm/cli/onboard.py", re.compile(r"`cpm (?:brief <id>|add task|edit <id>)`"), "an earlier agent line"),
    # The tests pin those earlier texts literally, as the repositories hold them, so a change to the
    # constants cannot also change what the tests expect to be rewritten.
    ("tests/cli/test_onboard.py", re.compile(r"`cpm (?:brief <id>|add task|edit <id>)`"), "an earlier agent line"),
    ("tests/cli/test_hook.py", re.compile(r"installed by cpmx? install-hook|exec cpm check-nodes"), "the hook installed before"),
    ("tests/cli/test_status_from_commits.py",
     re.compile(r"installed by cpmx? onboard|exec cpm (?:check-commit|status)|Status from commits; cpm/cli/status\.py"),
     "the hooks installed before"),
    ("tests/cli/test_onboard.py", re.compile(re.escape('MARKED_BEFORE = ".cpm"')), "the marker's old name"),
    ("tests/cli/test_project_tree.py", re.compile(re.escape('MARKED_BEFORE = ".cpm"')), "the marker's old name"),
    # A release tool's scan, where one is present, lists the old names it flags.
    ("release/release.py", re.compile(re.escape('PRIVATE = re.compile(r"') + r'[^"]*"'), "the release scan's private names"),
    # The brand's record of the name it replaced and of this guard.
    (None, re.compile(re.escape("| cpm, as the public name | The PyPI distribution `cpm` is taken (Cross Package Manager), "
                                "and other tools install a `cpm` command. |")), "the names set aside"),
    (None, re.compile(re.escape("`cpm` survives only as the alias in `import cranepm as cpm`")), "the requirement"),
    (None, re.compile(re.escape("Decided; replaces `cpm`")), "the technical name's status"),
    (None, re.compile(re.escape("keeps its `.cpm` marker, read where no `.cranepm` stands")), "the old marker's reading"),
    (None, re.compile(re.escape("that `cpm` appears as a name nowhere but the import alias")), "this guard's description"),
    (None, re.compile(re.escape("such as a stray \"PM Dashboard\", an old package name, a `cpm` console script or a `.cpm` "
                                "marker")), "this guard's description"),
    (THIS, re.compile(r".*"), "this file, which spells what it allows and plants"),
]


def stray(name: str, text: str) -> bool:
    """Whether `text`, a line or the path of the file `name`, names cpm or an old display name outside every
    span an allowance for that file matches in it."""
    spans = [match.span() for path, pattern, _ in ALLOWED if path in (None, name) for match in pattern.finditer(text)]
    return any(not any(start <= hit.start() and hit.end() <= end for start, end in spans)
               for hit in OLD_NAMES.finditer(text))


def scope(public: dict[str, Path], names: list[str], root: Path) -> dict[str, Path]:
    """The files the guard reads, by name, each to where its text is read: the `public` files, from where
    their public copy holds them, and each other of the tracked `names` outside RECORDS, from `root`."""
    return public | {name: root / name for name in names if name not in public and not name.startswith(RECORDS)}


def strays(files: dict[str, Path]) -> list[str]:
    """Each path or line of `files`, a name to where its text is read, that names cpm, or an old display
    name, outside the allowances."""
    found = []
    for name, path in files.items():
        if stray(name, name):
            found.append(f"{name}: the path names cpm")
        try:
            text = path.read_text()
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            line = ESCAPE.sub(lambda escape: chr(int(escape.group(1), 16)), line)
            if stray(name, line):
                found.append(f"{name}:{number}: {line.strip()[:100]}")
    return found


def guide_values(root: Path) -> dict[str, str]:
    """The name, descriptor, tagline, website and technical name as the brand guide's Name table states them."""
    rows = dict(re.findall(r"^\| (Name|Descriptor|Tagline|Website|Technical name) \| (.+?) \|$",
                           (root / GUIDE).read_text(), re.M))
    return {"name": rows["Name"].split(",")[0], "descriptor": rows["Descriptor"], "tagline": rows["Tagline"],
            "website": rows["Website"].split(",")[0],
            "technical": re.match(r"`([^`]+)`", rows["Technical name"]).group(1)}


def guide_colours(root: Path) -> dict[str, str]:
    """The brand colours as the brand guide's Colours table states them, by name, in uppercase hex."""
    return {name: value.upper() for name, value in
            re.findall(r"^\| (Navy|Gold|Neutral light) \| `(#[0-9A-Fa-f]{6})` \|", (root / GUIDE).read_text(), re.M)}


# The brand colours' tokens, by the guide's name: the TypeScript constant and the CSS variable.
BRAND_TOKENS = {"Navy": ("brandNavy", "--brand-navy"), "Gold": ("brandGold", "--brand-gold"),
                "Neutral light": ("brandNeutralLight", "--brand-neutral-light")}
TOKEN_FILES = ("frontend/src/tokens.ts", "frontend/src/styles/variables.css")


def brand_colour_uses(root: Path, names: list[str]) -> list[str]:
    """Each line of a frontend source outside the token files that names a brand colour's token, or gold's
    value. Neutral light's value is also the dashboard's primary text (textPrimary), a neutral that carries
    no meaning, so only its token is searched."""
    gold = guide_colours(root)["Gold"]
    words = [word for pair in BRAND_TOKENS.values() for word in pair]
    found = []
    for name in names:
        if not name.startswith("frontend/src/") or name in TOKEN_FILES:
            continue
        for number, line in enumerate((root / name).read_text().splitlines(), 1):
            if any(word in line for word in words) or gold in line.upper():
                found.append(f"{name}:{number}: {line.strip()[:100]}")
    return found


def placements(root: Path, names: list[str]) -> list[str]:
    """Each placement under `root` that differs from the brand guide, one line each; `names` are the
    tracked files, which hold the package's folder and the release tool where they are present."""
    want = guide_values(root)
    name, descriptor, technical = want["name"], want["descriptor"], want["technical"]
    raw = f"https://raw.githubusercontent.com/{technical}/{technical}/main"  # the repository's files on GitHub
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    package = json.loads((root / "frontend" / "package.json").read_text())
    brand_ts = (root / "frontend" / "src" / "brand.ts").read_text()
    constants = dict(re.findall(r"^export const (\w+) = '([^']*)';$", brand_ts, re.M))
    shell = (root / "frontend" / "src" / "components" / "DashboardShell.tsx").read_text()
    header = re.search(r'className="dashboard-title-name">([^<]*)</span>', shell)
    mark = re.search(r"^import \w+ from '\.\./\.\./\.\./(brand/[^']+)';$", shell, re.M)
    index_html = (root / "frontend" / "index.html").read_text()
    readme = (root / "README.md").read_text()
    readme_manual = re.search(r"The manual is at \[[^\]]+\]\(([^)]+)\)", readme)
    manual_link = re.search(r"<a\s[^>]*?href=\{(\w+)\}[^>]*>", shell)
    lockup = re.match(r'<h1>\s*<picture>\s*<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">\s*'
                      r'<img alt="([^"]+)" src="([^"]+)"[^>]*>\s*</picture>\s*</h1>\n\n\*([^*]+)\*\n', readme)
    manual_front = re.match(r"# [^\n]+\n\n\*([^*]+)\*\n", (root / "manual" / "index.md").read_text())
    conf = (root / "manual" / "conf.py").read_text()
    tokens_ts = dict(re.findall(r"^export const (\w+) = '([^']*)';$",
                                (root / "frontend" / "src" / "tokens.ts").read_text(), re.M))
    css = dict(re.findall(r"^\s*(--[\w-]+): ([^;]+);$", (root / "frontend" / "src" / "styles" / "variables.css").read_text(), re.M))
    citation = yaml.safe_load((root / "CITATION.cff").read_text())
    environment = re.search(r"^name: (\S+)$", (root / "environment.yml").read_text(), re.M)
    sphinx = re.search(r'^project = "([^"]*)"$', (root / "manual" / "conf.py").read_text(), re.M)
    found = {
        "the display name in frontend/src/brand.ts": (constants.get("DISPLAY_NAME"), name),
        "the technical name in frontend/src/brand.ts": (constants.get("TECHNICAL_NAME"), technical),
        "the dashboard header": (header.group(1) if header else None, "{DISPLAY_NAME}"),
        "the dashboard header's mark": (mark.group(1) if mark else None, "brand/svg/mark-dark.svg"),
        "the manual's address in frontend/src/brand.ts": (constants.get("MANUAL_URL"), want["website"]),
        "the dashboard header's link to the manual": (manual_link.group(1) if manual_link else None, "MANUAL_URL"),
        "the README's link to the manual": (readme_manual.group(1) if readme_manual else None, want["website"]),
        "pyproject.toml's documentation URL": (project.get("urls", {}).get("Documentation"), want["website"]),
        "the browser tab icon": (re.findall(r'<link rel="icon" href="([^"]+)"', index_html),
                                 ["../brand/icons/favicon.ico", "../brand/svg/favicon-dark.svg"]),
        "the README's lockup": (lockup.groups()[:3] if lockup else None,  # absolute, so PyPI shows it too
                                (f"{raw}/brand/svg/horizontal-dark.svg", name, f"{raw}/brand/svg/horizontal-light.svg")),
        "the README's tagline": (lockup.group(4) if lockup else None, want["tagline"]),
        "the manual's tagline": (manual_front.group(1) if manual_front else None, want["tagline"]),
        "the manual's logo": (re.findall(r'^html_logo = "([^"]+)"$', conf, re.M), ["../brand/svg/horizontal-dark.svg"]),
        "the manual's favicon": (re.findall(r'^html_favicon = "([^"]+)"$', conf, re.M), ["../brand/icons/favicon.ico"]),
        "the brand colours in frontend/src/tokens.ts": (
            {colour: (tokens_ts.get(ts) or "").upper() for colour, (ts, _) in BRAND_TOKENS.items()}, guide_colours(root)),
        "the brand colours in frontend/src/styles/variables.css": (
            {colour: css.get(var, "").upper() for colour, (_, var) in BRAND_TOKENS.items()}, guide_colours(root)),
        "the browser tab title, filled from DISPLAY_NAME": (
            re.search(r"<title>(.*?)</title>", (root / "frontend" / "index.html").read_text()).group(1), ""),
        "pyproject.toml's description": (project.get("description"), descriptor),
        "frontend/package.json's description": (package.get("description"), descriptor),
        "CITATION.cff's title": (citation.get("title"), name),
        "CITATION.cff's abstract": (citation.get("abstract"), descriptor),
        "CITATION.cff's url": (citation.get("url"), want["website"]),
        "CITATION.cff's repository": (citation.get("repository-code"), f"https://github.com/{technical}/{technical}"),
        "the console scripts": (sorted(project.get("scripts", {})), [technical]),
        "the conda environment": (environment.group(1) if environment else None, technical),
        "the Python distribution": (project.get("name"), technical),
        "the Python package's folder": (sorted({name.split("/")[1] for name in names
                                                 if name.startswith("src/") and name.count("/") > 1}), [technical]),
        "the frontend package": (package.get("name"), technical),
        "the manual's project name": (sphinx.group(1) if sphinx else None, name),
        "TECHNICAL_NAME": (TECHNICAL_NAME, technical),
        "the place marker": (MARKER, f".{technical}"),
    }
    release = Path("release", "release.py")
    if release.as_posix() in names:  # only where a release tool is present
        repository = re.search(r'^PUBLIC_REPOSITORY = "([^"]+)"', (root / release).read_text(), re.M)
        found["the release's public repository"] = (repository.group(1) if repository else None, f"{technical}/{technical}")
    return [f"{what} is {have!r}, not {want!r}" for what, (have, want) in found.items() if have != want]


def test_every_brand_placement_equals_the_brand_guide() -> None:
    assert placements(ROOT, tracked(ROOT)) == []


def test_the_old_name_stands_only_where_allowed() -> None:
    assert strays(scope(public_files(), tracked(ROOT), ROOT)) == []


def test_the_brand_colours_mark_nothing_in_the_dashboard() -> None:
    assert brand_colour_uses(ROOT, tracked(ROOT)) == []


def test_planted_a_brand_colour_in_a_view_is_caught(tmp_path: Path) -> None:
    (tmp_path / "brand").mkdir()
    shutil.copy(ROOT / GUIDE, tmp_path / GUIDE)
    view = "frontend/src/components/Badge.tsx"
    (tmp_path / view).parent.mkdir(parents=True)
    (tmp_path / view).write_text("const late = { color: '#d7b56a' };\nconst done = { color: brandGold };\n")
    assert brand_colour_uses(tmp_path, [view]) == [f"{view}:1: const late = {{ color: '#d7b56a' }};",
                                                   f"{view}:2: const done = {{ color: brandGold }};"]


PLACED = ["brand/README.md", "pyproject.toml", "CITATION.cff", "environment.yml", "manual/conf.py", "manual/index.md", "README.md",
          "frontend/package.json", "frontend/index.html", "frontend/src/brand.ts", "frontend/src/tokens.ts",
          "frontend/src/styles/variables.css", "frontend/src/components/DashboardShell.tsx"]


PACKAGE = f"src/{TECHNICAL_NAME}/__init__.py"  # a file that places the package's folder


@pytest.fixture()
def copy(tmp_path: Path) -> Path:
    """The files the placements are read from, copied into a scratch folder, with the package's folder."""
    for name in PLACED:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    (tmp_path / PACKAGE).parent.mkdir(parents=True)
    (tmp_path / PACKAGE).touch()
    assert placements(tmp_path, [*PLACED, PACKAGE]) == []  # the copy agrees before the plant
    return tmp_path


def plant(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text, old
    path.write_text(text.replace(old, new, 1))


@pytest.mark.parametrize(("name", "old", "new", "found"), [
    ("frontend/src/components/DashboardShell.tsx", "{DISPLAY_NAME}", "PM Dashboard", "the dashboard header"),
    ("frontend/index.html", "<title></title>", "<title>PM Dashboard</title>", "the browser tab title"),
    ("frontend/src/brand.ts", "'CranePM'", "'Crane PM'", "the display name"),
    ("pyproject.toml", 'cranepm = "cranepm.cli.main:main"', 'cpm = "cranepm.cli.main:main"', "the console scripts"),
    ("pyproject.toml", 'name = "cranepm"', 'name = "cpm"', "the Python distribution"),
    ("frontend/package.json", '"name": "cranepm"', '"name": "cpm"', "the frontend package"),
    ("environment.yml", "name: cranepm", "name: cpm", "the conda environment"),
    ("manual/conf.py", 'project = "CranePM"', 'project = "cpm"', "the manual's project name"),
    ("pyproject.toml", 'description = "Purpose-driven', 'description = "A planner', "pyproject.toml's description"),
    ("CITATION.cff", "title: CranePM", "title: cpm", "CITATION.cff's title"),
    ("CITATION.cff", 'abstract: "Purpose-driven', 'abstract: "A planner', "CITATION.cff's abstract"),
    ("CITATION.cff", 'url: "https://docs.cranepm.org"', 'url: "https://cranepm.org"', "CITATION.cff's url"),
    ("CITATION.cff", "github.com/cranepm/cranepm", "github.com/someone/cranepm", "CITATION.cff's repository"),
    ("frontend/src/components/DashboardShell.tsx", "brand/svg/mark-dark.svg", "brand/svg/mark-light.svg",
     "the dashboard header's mark"),
    ("frontend/index.html", "../brand/icons/favicon.ico", "/favicon.ico", "the browser tab icon"),
    ("README.md", 'srcset="https://raw.githubusercontent.com/cranepm/cranepm/main/brand/svg/horizontal-dark.svg"',
     'srcset="https://raw.githubusercontent.com/cranepm/cranepm/main/brand/svg/horizontal-light.svg"', "the README's lockup"),
    ("README.md", "*Clarity by design.", "*Clarity by intent.", "the README's tagline"),
    ("manual/index.md", "*Clarity by design.", "*Clarity by intent.", "the manual's tagline"),
    ("manual/conf.py", "horizontal-dark.svg", "stacked-dark.svg", "the manual's logo"),
    ("manual/conf.py", 'html_favicon = "../brand/icons/favicon.ico"', 'html_favicon = "favicon.ico"',
     "the manual's favicon"),
    ("frontend/src/brand.ts", "'https://docs.cranepm.org'", "'https://cranepm.readthedocs.io'",
     "the manual's address in frontend/src/brand.ts"),
    ("frontend/src/components/DashboardShell.tsx", "href={MANUAL_URL}", 'href="https://docs.cranepm.org"',
     "the dashboard header's link to the manual"),
    ("README.md", "[docs.cranepm.org](https://docs.cranepm.org)", "[docs.cranepm.org](https://cranepm.readthedocs.io)",
     "the README's link to the manual"),
    ("pyproject.toml", 'Documentation = "https://docs.cranepm.org"', 'Documentation = "https://docs.cranepm.com"',
     "pyproject.toml's documentation URL"),
    ("frontend/src/tokens.ts", "brandGold = '#D7B56A'", "brandGold = '#E69F00'", "the brand colours in frontend/src/tokens.ts"),
    ("frontend/src/styles/variables.css", "--brand-navy: #0F2836", "--brand-navy: #0F2837",
     "the brand colours in frontend/src/styles/variables.css"),
    ("README.md", 'src="https://raw.githubusercontent.com/cranepm/cranepm/main/brand/svg/horizontal-light.svg"',
     'src="brand/svg/horizontal-light.svg"', "the README's lockup"),
], ids=["header", "title", "display-name", "console-script", "distribution", "frontend-package", "environment",
        "manual", "descriptor", "citation-title", "citation-abstract", "citation-url", "citation-repository", "header-mark", "tab-icon", "readme-lockup", "readme-tagline", "manual-tagline",
        "manual-logo", "manual-favicon", "manual-address", "header-manual-link", "readme-manual-link",
        "documentation-url", "tokens-ts", "variables-css", "readme-lockup-relative"])
def test_planted_a_placement_off_the_brand_guide_is_caught(copy: Path, name: str, old: str, new: str, found: str) -> None:
    plant(copy / name, old, new)
    found_lines = placements(copy, [*PLACED, PACKAGE])
    assert [line for line in found_lines if line.startswith(found)], found_lines


def test_planted_an_old_package_folder_is_caught(copy: Path) -> None:
    (copy / "src" / "cpm").mkdir()
    (copy / "src" / "cpm" / "__init__.py").touch()
    assert [line for line in placements(copy, [*PLACED, PACKAGE, "src/cpm/__init__.py"])
            if line.startswith("the Python package's folder")]


def test_planted_an_untracked_cache_folder_passes_and_its_tracked_file_is_caught(copy: Path) -> None:
    # A cache of bytecode a rename left is untracked, so it is no part of the brand; the control: the same
    # folder, once a file in it is tracked, is caught.
    git = ["git", "-C", str(copy)]
    subprocess.run([*git, "init", "-q"], check=True, env=git_env(copy))
    subprocess.run([*git, "add", "--", *PLACED, PACKAGE], check=True, env=git_env(copy))
    cache = copy / "src" / "cpm" / "__pycache__" / "places.cpython-314.pyc"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"stale")
    assert placements(copy, tracked(copy)) == []
    subprocess.run([*git, "add", "-f", "--", cache.relative_to(copy).as_posix()], check=True, env=git_env(copy))
    assert [line for line in placements(copy, tracked(copy)) if line.startswith("the Python package's folder")]


@pytest.mark.parametrize(("name", "line"), [
    ("frontend/src/components/Header.tsx", "      PM Dashboard\n"),
    ("pyproject.toml", 'cpm = "cranepm.cli.main:main"\n'),
    ("manual/plan.md", "Run `cpm load` to refresh the store.\n"),
    ("src/cranepm/cli/places.py", 'MARKER = ".cpm"\n'),
    ("README.md", "CranePM, once called cpm, plans your work.\n"),
], ids=["display-name", "console-script", "command", "marker", "prose"])
def test_planted_a_stray_old_name_is_caught(tmp_path: Path, name: str, line: str) -> None:
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(f"before\n{line}after\n")
    assert strays({name: tmp_path / name}) == [f"{name}:2: {line.strip()}"]


def test_planted_a_marker_file_under_the_old_name_is_caught(tmp_path: Path) -> None:
    (tmp_path / "governance").mkdir()
    (tmp_path / "governance" / ".cpm").write_text('project = "x"\n')
    assert strays({"governance/.cpm": tmp_path / "governance" / ".cpm"}) == ["governance/.cpm: the path names cpm"]


def test_planted_the_old_name_beside_an_allowed_name_is_caught(tmp_path: Path) -> None:
    # An allowance allows the name it matches, not its line: a guard that allowed the whole line passed this
    # one, as it passed a long line that quoted the old name beside a folder's name.
    (tmp_path / "README.md").write_text("Write import cranepm as cpm.\nWrite import cranepm as cpm, then run cpm load.\n")
    assert strays({"README.md": tmp_path / "README.md"}) == ["README.md:2: Write import cranepm as cpm, then run cpm load."]


def test_planted_the_old_name_as_a_json_escape_is_caught(tmp_path: Path) -> None:
    # The control: an escape of another character passes.
    (tmp_path / "cards.json").write_text('{"why": "an em dash, \\u2014,",\n "how": "run \\u0063pm load"}\n')
    assert strays({"cards.json": tmp_path / "cards.json"}) == ['cards.json:2: "how": "run cpm load"}']


def test_planted_the_old_name_in_each_kind_of_file_read_is_caught_and_in_a_private_record_is_not(tmp_path: Path) -> None:
    """One tracked file of each folder at the root, public and private apart, as the repository's public copy
    sorts them, planted with the old name: each is caught but a private record under docs/. In a repository
    that keeps nothing private, every one is caught."""
    public = public_files()
    kinds = {(name in public, name.split("/")[0]): name for name in tracked(ROOT) if name != THIS}
    planted = sorted(kinds.values())
    for name in planted:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("before\nRun cpm load.\nafter\n")
    records = [name for name in planted if name not in public and name.startswith(RECORDS)]
    found = strays(scope({name: tmp_path / name for name in planted if name in public}, planted, tmp_path))
    assert sorted(found) == sorted(f"{name}:2: Run cpm load." for name in planted if name not in records)
    if (ROOT / CONFIG).is_file():  # the controls: a config keeps private records, and private files agents follow
        assert records and [name for name in planted if name not in public and name not in records]


def test_planted_a_record_under_docs_is_caught_where_every_file_is_public(tmp_path: Path) -> None:
    name = RECORDS + "notes.md"
    (tmp_path / name).parent.mkdir(parents=True)
    (tmp_path / name).write_text("Run cpm load.\n")
    assert strays(scope({name: tmp_path / name}, [name], tmp_path)) == [f"{name}:1: Run cpm load."]
    assert strays(scope({}, [name], tmp_path)) == []  # the control: kept private, it is a record


def test_the_alias_and_the_method_are_no_stray(tmp_path: Path) -> None:
    # The controls: the alias BRAND keeps, and CPM, the critical path method, pass.
    (tmp_path / "a.py").write_text("import cranepm as cpm\n# the CPM pass and CpmScheduler\n")
    assert strays({"a.py": tmp_path / "a.py"}) == []
