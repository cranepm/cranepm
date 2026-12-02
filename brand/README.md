# CranePM brand

These files are CranePM's logo and icons, and this page is how to use them and who may. Changes to the name, the mark or the colours are proposed in an issue and decided there.

## Name

| | |
| --- | --- |
| Name | CranePM, one word, with capital C, P and M |
| Descriptor | Purpose-driven project management and execution |
| Tagline | Clarity by design. Freedom in motion. |
| Website | https://docs.cranepm.org, the manual; cranepm.org leads there |
| Technical name | `cranepm`: the command, the Python package (`import cranepm`, or `import cranepm as cpm`), the PyPI and conda-forge packages, the conda environment, the repository, the `.cranepm` marker in each project folder, and the settings and data folders `~/.config/cranepm` and `~/.local/share/cranepm` |

## Colours

| Colour | Value | Use |
| --- | --- | --- |
| Navy | `#0F2836` | The mark's body on light surfaces |
| Gold | `#D7B56A` | The mark's accent on every surface |
| Neutral light | `#E6E6E6` | The mark's body on dark surfaces |

These three colours belong to the mark. The dashboard has its own palette in `frontend/src/tokens.ts`, in which every colour carries a meaning (status, critical path, links) and meets WCAG contrast on its background. Brand colours stay out of it: gold marks nothing in the data, and the dashboard's surfaces stay neutral.

## Files

| File | Use |
| --- | --- |
| `svg/mark-light.svg` | The crane, on light surfaces |
| `svg/mark-dark.svg` | The crane, on dark surfaces |
| `svg/horizontal-light.svg`, `svg/horizontal-dark.svg` | The main logo: the crane beside the name |
| `svg/stacked-*.svg` | The crane above the name, where the space is tall |
| `svg/wordmark-*.svg` | The name alone |
| `svg/*-mono-dark.svg`, `svg/*-mono-light.svg` | One colour, for print or a single-ink use: `mono-dark` is navy ink, `mono-light` is neutral-light ink |
| `svg/app-icon-*.svg`, `icons/app-icon-*-<px>.png` | Square app icons, 16 to 512 px |
| `svg/favicon-*.svg`, `icons/favicon*.ico`, `icons/favicon-*-<px>.png` | The crane drawn for small sizes, 16 to 64 px |
| `icons/apple-touch-icon.png` | The 180 px home-screen icon |
| `social-preview.png` | The 1280 × 640 image GitHub shows for the repository |
| `fonts/` | Inter, the wordmark's and the dashboard's typeface, with its licence, `fonts/OFL.txt` |
| `wordmark.py` | Outlines the name into every lockup from the typeface: `make brand` reruns it and the social preview |

`light` and `dark` name the surface a file sits on, except in the `mono` files, where they name the ink.

## Using the mark

- Use the files as they are: their colours, shapes and proportions are the mark.
- Pick the file for the surface: `-light` on a light background, `-dark` on a dark one, so the crane always stands out from it.
- Scale a file evenly, keeping its proportions.
- At icon sizes, 64 px and below, use the favicon files: they are drawn to stay clear when small.
- When the name is written beside the mark as text, write it CranePM.

## Trademark

CranePM™ and the crane logo are trademarks of B. L. Alterman. The licence in [LICENSE](../LICENSE) (BSD 3-Clause) covers CranePM's source code. It grants no right to the CranePM name or logo, and the logo files in this folder are outside it. The fonts in `fonts/` are Inter, under its own licence, the SIL Open Font License 1.1 (`fonts/OFL.txt`).

### Free to do

- Use, modify and redistribute the code under its licence, forks included.
- Say in words that your work uses, works with or is based on CranePM.
- Use the logo files unchanged, as Using the mark, above, describes, to refer to CranePM itself: in an article, a talk, a list of tools or a link to the project.

### Asked of the maintainer first

- A name or logo for a fork, a modified version or another product that uses "CranePM" or the crane. A fork takes a name and logo of its own and may say it is based on CranePM.
- A changed version of the logo, or the logo used for anything other than CranePM.
- Anything that suggests the CranePM project made, endorses or supports your work.

Ask in an issue on the project's repository.
