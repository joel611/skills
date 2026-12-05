---
name: alchemy-setup
description: Set up Cloudflare deployment with Alchemy v2 and GitHub Actions, single `staging` environment. Use when making a project ready to deploy to Cloudflare, adding `alchemy.run.ts` or `stacks/github.ts`, syncing env files to GitHub (`gh:setup-ci`, `gh:env`), or migrating an Alchemy v1 stack.
---

# alchemy-setup

One deployed environment: `staging`. The stack rejects every other stage.

Write config and verify it locally. `plan`, `deploy`, `destroy`, `gh:setup-ci` and a real `gh:env` write to the user's accounts: run them only when asked.

## Files

Copy from `references/`, then replace every `<placeholder>` and the sample bindings with the project's own.

| Template | Target |
| --- | --- |
| `alchemy.run.ts` | `alchemy.run.ts`, or beside existing infra code |
| `github.ts` | `stacks/github.ts` |
| `gh-env.ts`, `gh-env.test.ts` | `scripts/` |
| `deploy.yml` | `.github/workflows/deploy.yml` |
| `env.staging.example` | `.env.staging.example` |

## Steps

1. **Inventory.** List every binding, env var, secret, cron and migration directory the Worker reads, from its source and existing deploy config. Done when each has a line in the stack, or a stated reason it has none (a process hosted off Cloudflare keeps its secrets there).
2. **Install.** `alchemy`, `@alchemy.run/cloudflare`, `@alchemy.run/github` pinned to one identical 2.x version. Add `effect`, `@effect/platform-bun`, `@effect/platform-node` satisfying its peer ranges (`npm view alchemy@<v> peerDependencies`).
3. **Copy and adapt.** Keep these names in step across stack, workflow, `.env.staging.example` and `VARIABLE_KEYS`.
4. **Scripts** in `package.json` (prefix `plan:` and `deploy:` with the asset build if there is one; add the stack path if not at root):
   ```json
   "plan:staging": "alchemy plan --stage staging",
   "deploy:staging": "alchemy deploy --stage staging",
   "destroy:staging": "alchemy destroy --stage staging",
   "gh:setup-ci": "alchemy deploy stacks/github.ts",
   "gh:env": "node scripts/gh-env.ts"
   ```
5. **Repo wiring.** `.gitignore` has `.env.*` and `!.env*.example`, proven with `git check-ignore .env.staging`. `tsconfig.json` includes `stacks` and `scripts`. The test script runs `gh-env.test.ts`.
6. **Runbook.** Document the order below in the project's deploy docs.
7. **Verify** without cloud writes: typecheck, tests, build, any local Worker/D1 smoke test, importing both stack files, `bun run gh:env --file .env.staging.example --dry-run`. Report `plan` and `deploy` as not run.

## User's run order

1. Fill `.env.staging`.
2. `bunx alchemy profile create default`, then `bunx alchemy profile edit --profile default --add Cloudflare`.
3. `bun run plan:staging --env-file .env.staging`, then `bun run deploy:staging --env-file .env.staging`.
4. For CI: create an `admin` profile and add Cloudflare ("API Token or API Key"; OAuth cannot manage tokens) and GitHub to it. The Cloudflare credential is root.
5. `bun run gh:setup-ci --profile admin` creates the GitHub `staging` environment and writes the scoped token and account id.
6. `bun run gh:env`. It needs the environment from step 5. Run the `gh-accounts` skill first if several accounts are logged in.

## Gotchas

- Alchemy v2 and Effect APIs move between betas. Confirm props and `Config` functions against the installed `node_modules` source.
- `Config.Redacted` accepts an empty string, and an unset GitHub value expands to `""`. Read secrets through `Config.NonEmptyString`; wrap optional ones in `Config.option` or `Config.withDefault`.
- An explicit `--env-file` beats the shell, including the `.env` Bun auto-loads. Without the flag the shell wins.
- Compatibility dates from `2026-08-04` include `nodejs_compat` by default.
- `Cloudflare.state()` keeps its token in Secrets Store, so the CI token needs `Secrets Store Write`.
- Extra token permission groups: `Workers KV Storage Write`, `Workers R2 Storage Write`, `Workers Containers Write`.
- GitHub environments on a private repo need a paid plan. Check before step 5 and tell the user.
- Merging `deploy.yml` before steps 5 and 6 gives a failing deploy on `main`.
- Turn Worker observability off if request URLs carry tokens.
- Moving a v1 stack with live resources to v2 can create new, empty ones. Ask before changing stage or resource names.
