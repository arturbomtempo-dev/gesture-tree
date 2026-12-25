# Contributing to Gesture Tree

Thank you for your interest in contributing to Gesture Tree. This guide describes how we work so that every change, whether code, documentation or configuration, is easy to review and safe to merge.

## Table of contents

- [Ground rules](#ground-rules)
- [Branching model](#branching-model)
- [Commit messages](#commit-messages)
- [Code style](#code-style)
- [Issues](#issues)
- [Pull requests](#pull-requests)

## Ground rules

1. **Never commit directly to `main`.** Every change reaches `main` through a pull request, so it is always reviewed.
2. **One branch per feature, fix or task.** Do not mix unrelated changes in the same branch; it keeps reviews focused and avoids conflicts.
3. **Every pull request needs an approving review** from the maintainer before it is merged.
4. **Delete working branches after merging.** Remove your local copy with `git branch -d <branch>`.
5. **Never delete `main`**, and **never force-push to it.** Rewriting shared history can cause other contributors to lose work.
6. **Keep your branch up to date.** Pull frequently and bring the latest `main` into your branch before opening a pull request.
7. **Never commit secrets**: `.env` files, Vercel tokens or any other credentials. Use environment variables and keep them out of version control.

## Branching model

`main` holds the stable version of the project. Every merge into it comes from an approved pull request with passing tests, lint, formatting and type checks. Every push to `main` publishes a new version of the website on Vercel.

### Branch names

Use the format `<type>/<short-description>` in lowercase, separating words with hyphens. When the work is tracked by an issue, include its number, for example `fix/12-pinch-false-trigger`.

| Type        | Use for                                           | Example                     |
| ----------- | ------------------------------------------------- | --------------------------- |
| `feat/`     | A new feature                                     | `feat/wave-gesture`         |
| `fix/`      | A bug fix                                         | `fix/twirl-direction-flip`  |
| `docs/`     | Documentation-only changes                        | `docs/update-readme`        |
| `refactor/` | Code improvements that do not change behavior     | `refactor/split-renderer`   |
| `test/`     | Adding or adjusting tests                         | `test/zoom-limits`          |
| `perf/`     | Performance improvements                          | `perf/intro-glyph-atlas`    |
| `chore/`    | Maintenance, dependencies and build configuration | `chore/update-dependencies` |
| `style/`    | Formatting changes that do not affect logic       | `style/standardize-css`     |

## Commit messages

This project follows the [Conventional Commits](https://www.conventionalcommits.org/) specification. Write messages **in English**, in the imperative mood, and explain _why_ the change was made rather than only what changed.

```
<type>[optional scope]: <description>

[optional body]
```

Use `app` as the scope for changes to the Python gesture app and `site` for changes to the Nuxt website.

Example: `fix(app): ignore pinches while the hand is closed`

Keep commits atomic: one logical change per commit.

| Type       | Meaning                                              |
| ---------- | ---------------------------------------------------- |
| `feat`     | A new feature                                        |
| `fix`      | A bug fix                                            |
| `docs`     | Documentation changes                                |
| `refactor` | A change that neither fixes a bug nor adds a feature |
| `test`     | Adding or correcting tests                           |
| `perf`     | A change that improves performance                   |
| `chore`    | Maintenance, dependencies and configuration          |
| `style`    | Formatting changes that do not affect logic          |

## Code style

- Code, commit messages and documentation are written **in English**. The visible content of the website is written in Brazilian Portuguese.
- **Gesture app:** Ruff formats and lints the code, with lines up to 120 characters.
- **Website:** Prettier formats the code (4 spaces, single quotes, lines up to 100 characters). Components live in `components/<domain>/<Name>/index.vue`, use BEM class names and scoped CSS.
- When changing gesture recognition, add tests with synthetic hands (`tests/handmade.py`) that cover both the new behavior and the gestures it must not be confused with.
- When changing the website intro, check that the animation stays smooth on a phone and in Safari.

## Issues

When you open an issue, describe what happens, what you expected, the steps to reproduce it and your environment (operating system, Python version or browser, and camera model when the problem involves gestures). For feature requests, explain the problem the feature solves.

## Pull requests

- Describe what changes and how to test it.
- Link the related issue. Use `Closes #NN` when the pull request fully resolves it.
- Describe anything that was removed or moved.
- Add a screenshot or a short recording when the change is visual.
- Before opening the pull request, run the checks of every project you changed:
  - in `gesture-tree`: `pytest`, `ruff format --check .` and `ruff check .`;
  - in `site`: `npm run typecheck` and `npx prettier --check .`.

If you are unsure about something, open a discussion or ask the maintainer before making changes that depart from these conventions.
