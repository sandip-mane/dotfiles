---
name: pr-review
description: Use when asked to review a pull request, review a branch or diff, or check whether changed code follows conventions, can be cleaned up, or reuses existing code.
---

# PR Review

Review a change for correctness, authorization, reuse, convention adherence, and test quality — and **prove** the serious findings by running them.

## Core principles

**A finding you have not executed is a suspicion, not a finding.** Reading code tells you what it looks like; running it tells you what it does. Every blocking claim carries real output — a status code, an error message, a query log — captured from the branch. Anything you could not execute is labelled unverified.

**Green CI is not evidence of correctness.** Tests frequently pass because they avoid the broken path. Look for what the tests *don't* exercise; that gap is often the finding.

**The convention lives in the codebase, not in your training data.** Judge the change against its neighbours, not against generic best practice. But a pattern the diff copies from a neighbour still has to justify itself. When the neighbour is redundant, the finding covers both.

## Before you start

1. If the repo has an `LLM.md` at the root, read it — `CLAUDE.md` and `AGENTS.md` are auto-loaded, `LLM.md` is not.
2. Confirm the target: a PR URL, a number, a branch name, or "the current diff".
3. Prefer a high reasoning effort. Reuse and convention findings depend on holding a lot of the codebase in mind at once.

## Step 1: Gather the change

```bash
gh pr view <N> --json title,body,author,state,files,additions,deletions
gh pr diff <N>
```

If the body references an issue (`Fixes #NNNN`), read it. The stated intent is what you check completeness against — a PR titled "build API and CLI" that ships only the API half is a finding no amount of line-by-line reading will surface.

Read what reviewers have already said: `gh api repos/<o>/<r>/pulls/<N>/reviews`, `.../pulls/<N>/comments` and `.../issues/<N>/comments`. Don't present a point someone has already raised as new. Mark it "already raised by @x", and add only what your review adds to it (for example, executed proof). An unresolved human comment is context for the review, not something to repeat.

If the body says the change depends on unmerged PRs in other repos (e.g. "Depends on neetozone/neeto-foo-nano#123"), read those diffs and **review the web PR as if they were merged and released**. Everyone knows the dependency gems still need releasing and bumping. So don't report a missing gem bump, failing tests or red CI caused by the pinned old version, or behaviour that only breaks on the old version. Before running probes, point the Gemfile at the dependency branch, or work out from the dependency's diff what the code would do. A finding counts only if it still holds once the dependencies land.

Then **check out the branch into a worktree**. Never use `gh pr checkout` or `git checkout` in the user's repo. It may have uncommitted work, a running server, or a branch they're in the middle of.

```bash
git fetch origin pull/<N>/head
git worktree add --detach "${TMPDIR:-/tmp}/pr-review/<repo>-<N>" FETCH_HEAD
```

To review a branch instead of a PR, run `git fetch origin <branch>` and use `origin/<branch>` in place of `FETCH_HEAD`. A detached HEAD avoids "already checked out" errors when the branch is also open in the main checkout. If the worktree path already exists from an earlier review, remove it first (Step 6).

To review "the current diff", review it in place. The change is the uncommitted work itself, so there's nothing to check out.

The worktree only contains tracked files. Copy in the gitignored files the app needs to boot and run tests, such as `.env*`, `config/master.key` and `config/database.yml`.

Compare the branch against the main checkout's working tree, not against the PR's base: `git diff --quiet HEAD <FETCH_HEAD> -- Gemfile.lock yarn.lock db/schema.rb` run in the main checkout.
- Lockfiles identical → reuse the main checkout's gems with `BUNDLE_PATH=<main>/vendor/bundle` rather than symlinking (a tracked `vendor/bundle/` turns `ln -s` into a nested link). Otherwise `bundle install` into the worktree.
- Don't symlink `node_modules` for linting. Lint plugins resolve repo files relative to their own location, which points back at the base checkout and gives false results. Install, or lint from the main checkout with the branch's files.
- Schema differs → use a separate test database, as described below. Never run `db:test:prepare` against the shared database.

If the schema differs, give the worktree its own test database so the shared one keeps the main checkout's schema. Rename the database in the worktree's copy of `config/database.yml` (e.g. `<name>_pr_<N>`), then run `bin/rails db:test:prepare`. Write the name down, because Step 6 drops it.

**From here on, every command runs in the worktree and every file path points under it.** Shell variables don't persist between tool calls, so use the absolute worktree path literally: `cd <wt> && …`, `git -C <wt> …`, and `Read <wt>/app/...`. Reading a file under the main repo path shows you the base branch, not the PR.

Reviewing from the diff alone is the single biggest cause of wrong findings. You need the branch on disk to grep for callers, read the definitions the diff depends on, and run probes.

## Step 2: Establish the convention baseline

Do this before judging anything. It is what separates a real review from generic advice.

**a. Prior art in the same repo.** For every new file, find its closest existing sibling and compare the approach. A new `Api::External::V1::FooController` is reviewed against the existing `Api::V1::FooController`.

**b. Prior art in sibling repos.** Organizations that run many similar services (a monorepo, or a set of sibling product repos cloned side by side) keep their conventions there. The same file usually exists next door:

```bash
cd <dir containing the sibling repos>
for d in */; do f="$d/<path/of/the/new/file>"; \
  [ -f "$f" ] && echo "--- $f ---" && cat "$f"; done
```

If another service already solved this — pagination helper, base controller, serializer layout — the change should match it or justify diverging.

**c. Read the dependencies the change inherits from.** Framework code inherits enormous behaviour from base classes, mixins, and packages. You cannot judge a class without reading what it inherits and includes.

```bash
bundle info <gem> --path        # Ruby
# or: cat node_modules/<pkg>/... , go doc, etc.
```

Read at minimum: every base class in the new class's chain, and every `include` / mixin / `skip_before_action`-style opt-out it declares. And any shared module the change adds to a model — it may already define the thing being added.

**d. Read the models/types the diff touches.** The full association, scope, and method list. This is where "you reinvented something that already exists" findings come from.

## Step 3: Review passes

Run every pass that applies to the languages in the diff. Skip the rest explicitly — say which passes produced nothing rather than padding. Record each finding with `file:line`, the offending code, and the concrete fix.

### Pass A — Correctness, auth, and authorization

The highest-value pass.

- **Who is the caller, really?** Trace every authentication path the endpoint accepts. When a base class opts out of the normal auth filter, the "current user" on that path may be `nil` — grep the new code for it and ask whether it is reachable. An endpoint that advertises two credential types and only works with one is the recurring version of this.
- **Does the authorization helper actually authorize?** Open the scope/guard being relied on and read its body. Helpers named like filters are often preload helpers that ignore the user entirely:
  ```ruby
  def resolve
    scope.includes(:project, :list, field_values: :field)   # filters NOTHING
  end
  ```
  A controller relying on that for authorization has none.
- **Is authorization symmetric?** When a change adds sibling endpoints, compare them line by line. One having an explicit authorize call and its sibling having nothing is almost always an oversight, not a decision.
- **Cross-tenant / cross-parent leakage.** A bare `Model.where(...)` where scoping through the parent (`@parent.things.where(...)`) would enforce the boundary.
- **Ignored return values.** A service invoked with no success/error check, where surrounding code checks it.
- **Unguarded parsing.** `Date.parse`, `JSON.parse`, `Integer()`, `parseInt` on stored or user-supplied data — raises and 500s on bad input.
- **Injection and secrets.** String-interpolated SQL, shell, or HTML built from user or record data; credentials or tokens committed; overly broad mass-assignment.
- **Is the fix at the source of truth?** When a change corrects how stored data looks or behaves (unlinked URLs, bad formatting, wrong derived values, missing normalization), check *where* it applies. A transform at render time in one client, while the stored data stays wrong, has to be repeated in every other consumer: a mobile app, the API, emails, exports, search. The fix belongs where the data is written (backend before persist, or the shared library that produces it), with a backfill for existing rows. Ask "if a React Native app read this record tomorrow, would it be correct?" If not, it is **blocking**, even when the client-side code is clean and the demo works.

### Pass B — Reuse, simplification, and existing code

**Assume the thing already exists until you have grepped and found it doesn't.** Most cleanup findings live here.

- **Does an association, scope, helper, or utility already do this?** A `case` on a param that rebuilds filtering the model already exposes as named associations.
- **Does an inherited module already define what's being added?** Read the mixin before accepting any new scope, validation, callback, or helper.
- **Is this duplicated from the analogous file?** Verbatim blocks — raw SQL joins, dependency lists, param builders — copied from an existing namespace into a new one belong in a shared scope, module, or base class used by both.
- **Are copy-pasted eager-loads actually used?** Compare the preload list against what the serializer emits. Preloading half a dozen associations for a partial that renders three fields is waste dragged along from the original.
- **Can these two files become one?** Two partials or components with identical bodies — one should call the other.
- **Dead code.** Private methods never called; names that promise something the body doesn't do.
- **Needless indirection.** Locals assigned once and used once; instance variables no view reads; methods that mutate state as a side effect after the fact instead of joining the chain.
- **Defensive no-ops.** For every `.to_s`, `.to_i`, `&.`, `|| ""`, `.presence`, `Array()`, `rescue nil` or nil-guard the diff adds, find out whether it ever changes the result. Check the column's `null:`/`default:` in the schema, the method's return type, and whether whatever receives the value (renderer, serializer, `where`, template) already handles nil. If it never changes the result, flag it. If the diff copies it from neighbouring lines, flag those lines too.
- **Wrong altitude.** Business logic, formatting, or SQL sitting in a controller action or a view.

Frame each as *"X already exists at `file:line` — use it"* or *"this is a verbatim copy of `file:line` — extract it"*. A reuse finding without a pointer to the existing code is not actionable.

### Pass C — Backend conventions

Match the repo, not the textbook.

- Class/module declaration style, file placement, naming — as the neighbours do it.
- Idiomatic API over stringly-typed equivalents (`.order(created_at: :asc)` over `.order("created_at asc")`; `record.attr` over `record["attr"]` when it's a real column — check the schema).
- Strong params / input validation; raising vs non-raising finders; filter placement and `only:`/`except:` correctness.
- Fat controller: logic that belongs in a model, scope, or service.
- Pagination on collection endpoints — check whether sibling services use a shared helper.
- Response shape: exposing internal ids where the rest of the API uses public identifiers; human-formatted dates where consumers need ISO 8601.
- **Edits to existing migrations.** When the PR modifies a file under `db/migrate/` or `db/data/` (`changeType: MODIFIED` in `gh pr view --json files`), report it. A migration already on the base branch has usually run in staging and production, so patching it to keep working with newer code (a stand-in model class, a guard, a rescue) changes nothing where it ran. The fix is to revert the edit and comment out the migration's body, keeping the class, the way the repo neutralizes its other run migrations (`grep -rlE "^\s+# def (up|change)" db/data db/migrate` finds them). A commented-out body also keeps fresh setups that replay every migration from failing. Confirm the migration ran with a read-only query on production, e.g. `SELECT version FROM data_migrations WHERE version = '<timestamp>'` (`schema_migrations` for `db/migrate`). If it has not run in production yet, commenting it out would skip it there: report that instead.
- Run the repo's linters over the changed paths and report only what they *don't* catch. Say so when they're clean — it tells the author the findings are substantive, not style.

### Pass D — Frontend

Apply the same standard as the backend.

- **Reusability.** Does a component, hook, util, or constant already exist — in the repo, in the design-system packages it depends on, or in a sibling repo? A hand-rolled modal, dropdown, table, empty state, or date formatter that duplicates a design-system component is a finding. Grep before concluding it's new. Code that will be needed twice should be extracted now; copy-pasted markup should become one component with props.
- **Clean, standard implementation.** How the rest of *this* codebase does it, not how the framework can be used in general:
  - Hooks: rules-of-hooks, correct dependency arrays, no state derivable from props or render, cleanup in effects.
  - Data access through the repo's standard layer (query hooks, `apis/` modules) — not ad-hoc requests inside a component.
  - User-facing strings through i18n, never hardcoded.
  - Naming, file placement, and export style consistent with neighbouring files.
  - No inline styles or magic numbers where design tokens or utility classes exist.
  - Prop drilling beyond two levels, or one component fetching + transforming + rendering, means split it.
- **Thoroughness.** The states a happy-path implementation forgets: loading, empty, and error; disabled/in-flight submit buttons and double-submit; optimistic updates rolled back on failure and cache invalidated after mutations; form validation and server-error surfacing; accessibility (labels, keyboard operability, focus management); stable list keys, not array indices; cleanup of listeners, timers, subscriptions.
- **Dead weight.** Unused imports, props, and state; commented-out code; stray `console.log`; leftover TODOs.
- Run the frontend linters over changed paths and report what they miss. Lint catches none of reusability, missing states, or accessibility.

### Pass E — Tests

- **Do the tests avoid the broken path?** The strongest signal in the review. If every test for an endpoint exercises credential type A while the code advertises A and B, B is probably broken and untested. Verify it yourself in Step 4.
- **Do comments narrate the authoring process?** Blocks explaining why a test was *adjusted* to match current behaviour, or why one code path was avoided, are authoring narration — and they usually **document a bug instead of fixing it**. Flag both the comment and the bug it hides.
- **Unused setup.** Fixtures, factories, or headers built in setup and never referenced.
- **Name/behaviour mismatch.** A test named for a condition it never exercises.
- **Missing coverage** for exactly the paths Pass A flagged: the other credential type, the non-member/cross-tenant case, the error branch.
- Repo test conventions: placement (e.g. cases before the `private` block, not after), factory usage, framework assertions over hand-rolled checks.
- **Tests for DB migrations.** Tests for schema migrations (`db/migrate/*`), data migrations (`db/data/*`) or `lib/data_ops` classes are unwanted, even if the repo already has some (e.g. `test/db/data/`, `test/db/migrate/`). They run once and then rot. Flag the test file for removal. Verify the migration with a probe in Step 4 instead, such as a run against seeded or production-shaped data.

## Step 4: Verify by execution

For each Pass A finding, write a throwaway probe and run it from the worktree. Put it where the test framework will load it.

```ruby
# test/controllers/zz_probe_test.rb
require "test_helper"

class ZzProbeTest < ActionDispatch::IntegrationTest
  def setup
    @organization = create(:organization)
    @user = create(:user, :admin, organization: @organization)
    @api_key = @organization.api_keys.create!(label: "Key 1")
    host! test_domain(@organization.subdomain)
  end

  def test_probe
    get api_external_v1_projects_path, headers: { "X-API-KEY": @api_key.token }
    puts "STATUS=#{response.status} BODY=#{response.body[0..400]}"
  end
end
```

Adapt the harness to the stack — the shape is the same everywhere: minimal fixture, one call, print the raw result. For services, jobs and mailers use `ActiveSupport::TestCase` (add `ActionMailer::TestHelper` and run `perform_enqueued_jobs` inside `Sidekiq::Testing.inline!` to see the rendered email).

| Suspicion | Probe |
|---|---|
| Breaks on one auth path | Call it with each accepted credential type; print status + body |
| Missing authorization | Authenticate as a user who is **not** a member of the parent record; print status |
| Authorization asymmetry | Run the same non-member probe against both sibling endpoints and compare |
| N+1 / wasted preload | Assert on query count, or tail the log for repeated queries |
| Unguarded parse | Seed the malformed value, then call |
| Change looks untested | Revert the changed line in the worktree, rerun the related tests, restore it. Still green = untested; quote the summary line |

**Print, don't assert.** A passing assertion of the wrong expectation proves nothing. Read real output and quote it literally in the report:

```
GET /api/external/v1/projects  with a valid X-API-KEY
STATUS=500
BODY={"error":"undefined method 'id' for nil"}
```

For frontend suspicions the equivalent is running the app or the relevant spec. If you cannot execute something, say so and mark that finding unverified.

## Step 5: Rank

| Tier | Contains |
|---|---|
| **Blocking** | Verified crashes, authorization/data leaks, data loss, breaking API changes, missing scope from the linked issue, fixes applied in one client instead of at the source of truth. Each with executed evidence. |
| **Conventions / cleanup** | Reuse misses, duplication, dead code, non-idiomatic implementation, response-shape concerns. |
| **Tests** | Green-for-wrong-reason, narration comments, unused setup, missing coverage. |

Pending releases of dependency PRs listed in the PR body are never findings, in any tier (see Step 1).

Most-severe first within each tier. Three real findings beat fifteen nitpicks — if a pass produced nothing, say so rather than inventing something.

## Step 6: Clean up

Do this whenever the review ends, whether it finished, was abandoned, or stopped on an error.

```bash
psql -lqt | cut -d'|' -f1 | grep '<review_db>'   # the review database plus any parallel-test copies (<review_db>-0, -1, …)
dropdb --if-exists <each name listed>
git worktree remove --force <wt>
git worktree prune
git status --short   # the user's checkout, unchanged from before the review
```

Drop only databases created for this review. First check that no name matches a database in the main checkout's `config/database.yml`. Never run `bin/rails db:drop` from the worktree: if its copied config still points at the shared database, that command drops the user's database. Commands are for Postgres; use the equivalent for other databases.

Removing the worktree also removes the probes. For an in-place "current diff" review, delete the probe files yourself with `rm -f`.

Never leave probe files, a review worktree, or a review database behind.

## Step 7: Report

Report in the chat by default. Only post to GitHub if asked; when asked, **REQUIRED SUB-SKILL:** use san:pr-suggest. To approve the PR, with or without findings, use san:pr-approve.

1. One line: what was reviewed, that you checked it out in a worktree and ran probes, and the linter status.
2. `## Blocking` — numbered. Each: a title ending in **— verified**, the `file:line` and code, why it's wrong (citing the `file:line` in the dependency/guard/model that proves it), the literal probe output, and the fix.
3. `## Conventions / cleanup` — numbered, continuing. Each: `file:line`, the code, and a concrete replacement snippet.
4. `## Frontend` — same shape, when frontend files changed.
5. `## Tests` — bullets.
6. Close with which findings you'd block on, and offer to push fixes.

Rules for the write-up:
- Every finding cites `file:line`. No "somewhere in the controller".
- Every finding shows the fix as code, not a description of code.
- Verified findings marked **verified**; everything else plainly labelled a suspicion.
- No praise padding, no restating the PR description.

## Red flags — stop and go back

- About to report a bug you have not run → Step 4.
- About to say "this could be extracted" without having grepped for the existing thing → Step 2, Pass B.
- Reviewing from the diff output only → create the worktree.
- About to run `gh pr checkout` or `git checkout` in the user's repo → create a worktree instead.
- Reading or grepping a path under the main repo mid-review → that's the base branch. Use the worktree path.
- About to end the review, or give up on it, with the worktree or review database still around → Step 6.
- Judging a class without having read its base class and mixins → read them.
- Trusting an authorization helper without opening its body → open it.
- Approving a fix because its output looks right, without asking whether it lives where the data is written → Pass A, source of truth.
- Concluding "tests pass, so it works" → find the path the tests avoid.
- Zero reuse findings in a change that adds a namespace parallel to an existing one → you have not compared them.
- Accepting a new line because "the lines next to it do the same" → check whether that shared pattern does anything (Pass B, defensive no-ops).
- About to list an edited migration as "checked and fine" → Pass C, edits to existing migrations.

## Rationalizations

| Excuse | Reality |
|---|---|
| "The diff is small, I don't need the branch" | Reuse and authorization findings come from code outside the diff. |
| "`gh pr checkout` is quicker than a worktree" | It changes the branch the user is on, along with their uncommitted work and running server. A worktree takes two commands. |
| "CI is green" | Tests routinely dodge the broken path. That dodge is itself the finding. |
| "It's obviously broken, I can see it" | Obvious-looking bugs are wrong often enough to matter. Run it. |
| "The author probably had a reason" | Then the reason belongs in the code. Report it and let them answer. |
| "It's only rendered in the web app, so a frontend fix is enough" | Every other consumer of the data still sees it broken. Fix it where it is written. |
| "Checking sibling repos is overkill" | It is where the convention lives. It takes one `for` loop. |
| "Frontend just needs a lint run" | Lint catches none of reusability, missing states, or accessibility. |
| "I'll note it as a possible issue" | Verify it or label it a suspicion. Never blur the two. |
| "Production already ran that migration, so editing it is harmless" | Harmless there, and useless. Comment out its body the way the repo does; that also keeps fresh setups working. |
