# Learned Conventions

> This file is auto-updated by the AI when user corrections reveal conventions.
> Each entry has a date and the rule learned. Do NOT delete entries — they accumulate over time.
> Format: `- YYYY-MM-DD: rule description`

## Corrections

## Preferences

## Discovered Conventions

- 2026-11-29: [shirdal-sentinel] Default branch is `main`; no Jira. Branches are `<type>/<slug>` (`feat/initiate-project`). Commit subjects are plain sentences in the imperative ("Add …"), no ticket key.
- 2026-11-29: [shirdal-sentinel] PR titles follow the Skillnir repo: `Feat: …`, `Fix: …`, `Chore: …`, `Refactor: …`. PR template is `.github/pull_request_template.md` (Summary, Changes, Test plan).
- 2026-11-29: [shirdal-sentinel] A release is made by a PR label: `release:patch`, `release:minor` or `release:major`. On merge, `.github/workflows/bump-version.yml` raises the version, promotes `[Unreleased]` in CHANGELOG.md, tags `vX.Y.Z` and creates the GitHub Release. Never raise the version by hand in a PR; write the changes under `## [Unreleased]`.
- 2026-11-29: [shirdal-sentinel] Milestones are named after the major version (`v1`). The active gh account for this repo is the personal one; its token has no `workflow` or `project` scope, so workflow files are pushed over SSH and `gh pr create -p` is never used.

<!-- Record per-repo facts as you learn them, e.g.:
- YYYY-MM-DD: This repo's default branch is <branch>; branches are <type>/<KEY>-<n>-<slug>.
- YYYY-MM-DD: Commit subject style here is [<KEY>-<n>] Title.
- YYYY-MM-DD: PR template is at <path>; required label taxonomy is <...>.
- YYYY-MM-DD: The linked Jira review status is "<Status>". -->
