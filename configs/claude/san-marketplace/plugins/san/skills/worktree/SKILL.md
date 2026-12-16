---
name: worktree
description: Use when asked to create, open, list, switch to or delete a worktree, a parallel working copy or a second checkout of a repo, or to work on a branch or pull request alongside the main checkout.
---

# Worktrees with worktrunk

On this machine worktrees are made and removed with worktrunk (`wt`). The user hooks in `~/.config/worktrunk/config.toml` set each new worktree up before `wt switch` returns:

1. `copy`: copy-on-write copies of the main checkout's gitignored `node_modules`, `vendor/bundle`, `.env*`, `.bundle`, `storage` and `.claude/settings.local.json`. They use almost no disk.
2. `deps`: `bundle install` / `yarn install`, only where the worktree's lockfiles differ from the main checkout's.
3. `db`: in a neeto Rails app, `neeto-db` writes `config/database.yml` and `config/redis.config`. It gives the worktree its own development and test databases, cloned from the main checkout's with PG18's `file_copy_method = clone`, and runs pending migrations.

On removal, the `pre-remove` hook drops the worktree's development, test and `test_N` databases. Claude Code's own worktrees (`claude --worktree`, subagents with worktree isolation) go through `wt` by themselves, via the `WorktreeCreate`/`WorktreeRemove` hooks.

## Quick reference

| Task | Command (in the main checkout) |
|---|---|
| New branch | `git fetch origin && wt switch --create <branch> --base origin/main --no-cd --yes` |
| Existing branch, local or on origin | `wt switch <branch> --no-cd --yes` |
| Pull request | `wt switch pr:123 --no-cd --yes` |
| List, with paths | `wt list --format=json` |
| Remove | `wt remove <branch> --foreground --yes` |
| Recreate a worktree's databases | `cd <path> && ~/.config/worktrunk/neeto-db setup` |

A worktree lives next to the main checkout at `<repo>.<branch>`, with `/` in the branch turned into `-`; for example `neeto-cal-web.30800-slot-rounding`. Without `--no-cd`, `wt` complains that it can't change your directory; run commands in the worktree with `cd <path> && <cmd>`.

## Create

1. Run `wt switch` as in the table. The hooks block until they finish: about 20 s when the main checkout is up to date with the branch's base. Add `bundle install` / `yarn install` time when the lockfiles differ, and migration time when the main checkout's database is behind. The hooks print `deps:` and `neeto-db:` lines.
2. To clone the main checkout's dev database, `neeto-db` closes its open connections and blocks new ones for about a second. A running dev server in the main checkout reconnects by itself, but a request in flight can fail. Say so when the main checkout's server is running.
3. Check the worktree has its own databases: the names in `<path>/config/database.yml` differ from those in the main checkout's.
4. Report the path, branch and database names. The dev server is `bin/launch` in the worktree; it picks free ports by itself. Tests are `bin/rails test`.

## While working in a worktree

- **Schema dumps.** The databases are copies of the main checkout's, so they may hold tables and migrations from whatever branch the main checkout is on. After running migrations in a worktree, read `git diff db/schema.rb` (and `db/data_schema.rb`, `db/structure.sql`). Keep only the changes this branch's own migrations made.
- **Gem and package links.** A worktree starts from its branch, without the main checkout's uncommitted `Gemfile` `path:` or yalc links. Redo them in the worktree when the work needs them.
- **Recreate the databases** when `neeto-db` failed partway: `cd <path> && ~/.config/worktrunk/neeto-db setup`. It leaves a database that already exists alone.

## Remove

1. Only remove worktrees you made in this session or that the user named.
2. Stop the dev server or other processes you started there.
3. `wt remove <branch> --foreground --yes`. The hook drops its databases, and the branch is deleted when it is merged.
4. If it refuses because of uncommitted changes or an unmerged branch, ask the user. Pass `--force` or `-D` only when they ask.

The user's shell also has `wtc <branch|pr:N> [task]`, which opens Claude in a worktree, and `wtprune`, which removes merged worktrees and merged local branches in every repo under `~/Work`. Suggest them; run `wtprune` only when asked.

## Never

| Don't | Because |
|---|---|
| `git worktree add` / `git worktree remove` | No copied dependencies, no `.env`, no databases. Removing by plain git skips the hook, and the databases stay behind. |
| `--no-hooks` on `wt switch` or `wt remove` | Same: it skips setup and teardown. |
| `bin/setup` in a worktree | `rake setup` drops and reseeds the worktree's databases, and it restarts OpenSearch for every checkout. |
| `bin/launch --strict` or `--sso` in a worktree | They take the main checkout's port, killing whatever holds it. |
| Point a worktree at the main checkout's databases, or edit those databases | Each checkout uses only its own. `neeto-db` refuses to share them. |
