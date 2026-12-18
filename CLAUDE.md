# notice-fidelity

## What this is
A plain-language checker for public notices. In v1 the user pastes an original notice and a revised version. The tool scores readability and checks whether the must-preserve facts survived the rewrite: dates (including deadlines), dollar amounts, and eligibility rules.

- Verification is the core product. Prioritize it over everything else.
- Generating rewrites is a stretch goal. Don't build it unless asked.
- v1.1 (not now) adds two fact types: required actions and legal obligations.
- v2 (not now) will run the same check on translations.
- Design the facts schema so v1.1 and v2 fit without a redesign: new fact types can be added, and nothing in it is English-specific.

## Stack
- Python 3.13, FastAPI, server-rendered HTML
- uv for everything: `uv add`, `uv run`. Never use pip directly.
- pytest, ruff, mypy
- Hosting: Render (free tier)

## How to work
- Plan before coding. Propose a plan and wait for approval before editing files.
- Keep tasks small and do only what was asked. If you notice something else worth doing, mention it; don't do it.
- Tests ship with every feature. A change isn't done until `pytest`, `ruff check`, and `mypy` all pass.
- Briefly explain non-obvious choices. The owner is learning and reviews every diff.
- Never weaken a check to make it pass: don't loosen, skip or delete tests,
  lint rules, type checks, accessibility rules or CI steps. If a check seems
  wrong, stop and explain why.

## Accessibility (non-negotiable: WCAG 2.2 AA)
- Semantic HTML: `lang`, `<title>`, one `<h1>`, `<main>`, proper landmarks
- Every form field has a visible `<label>`
- Everything works by keyboard; focus is always visible (never remove outlines)
- Sufficient color contrast
- Results and status messages are announced to screen readers. Prefer full page loads; if JavaScript updates the page, use `aria-live` and manage focus.
- No JavaScript unless asked

## Privacy and security
- Don't store or log user-submitted text.
- Never commit secrets. Use environment variables.

## Ask before
- Adding a dependency
- Changing CI or deployment config
- Deleting files
- Running `git push` or anything that changes the remote repo

## Commands
- Install/sync deps: `uv sync --locked`
- Install the test browser (once, after sync): `uv run playwright install chromium`
- Run tests: `uv run pytest`
- Lint: `uv run ruff check`
- Format check: `uv run ruff format --check`
- Type check: `uv run mypy`
- Run locally: `uv run uvicorn notice_fidelity.main:app --reload`

## Other
- uv's version must match in three places: your local install, `.github/workflows/ci.yml`, and the `UV_VERSION` environment variable in the Render dashboard. The Render value is set by hand, not in the repo, so update it there too whenever you upgrade uv.