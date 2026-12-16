# User Preferences

## General Rules
- When asked to plan, do NOT to create design spec docs unless the work is multi-commit or a big feature.
- Always ask for confirmation before committing, I prefer to review the code before its committed.
  - Exception: fixes made in response to review suggestions on an already-open PR (NeetoBugWatch, Greptile or human review comments) may be committed and pushed without asking, once tests and lint pass. Replying to those review comments and resolving their threads after the fix is pushed needs no confirmation either. Still summarize what was committed and posted afterwards.
- Use minimal to no code comments. Prefer self-explanatory code; only add a comment when the "why" is genuinely non-obvious, and keep it to a single concise line. This overrides matching surrounding style — do NOT match the comment density of existing verbose code; new comments stay minimal even in a heavily-commented file.
- Show times in IST (Asia/Kolkata) by default, not UTC, including timestamps from logs, CI, GitHub, deploys and DB queries.
  - Exception: when a time belongs to a user, organization or record in another time zone (e.g. a booking or a customer's profile timezone), show both: the time in their zone (labelled) and in IST, e.g. `09:00 EST (19:30 IST)`.
  - Keep raw UTC only where exactness requires it (e.g. query filters, cron expressions, code), and label it as UTC.
- Never add or modify Playwright tests (e.g. `playwright-tests/`), including their POMs, helpers and constants; I am not supposed to write them. When a review bot or plan calls for one, skip it and tell me instead.

## Production Access Rules
- Read-only production scripts/queries may run WITHOUT approval: SQL SELECTs via `neetodeploy pg cli`, and rails runner scripts that only read — ActiveRecord finders/count/pluck, inspecting records, read-only GET/list calls to external APIs.
- Anything else NEEDS my explicit approval of the exact script before running — show me the script and wait for a yes. Mutating means: any DB write (create/save/update/destroy/update_all, raw DML/DDL), enqueuing jobs, sending emails/notifications/webhooks, external API calls that create/modify/delete remote resources, or invoking app service objects/jobs/mailers (business logic may mutate internally even when it sounds read-only).
- When unsure whether a script is fully read-only, treat it as mutating and ask.
- Approval for one production script does NOT carry over to the next one.
- When a `neetodeploy` command is blocked by expired auth, re-authenticate WITHOUT asking, then re-run the blocked command. Both only re-authenticate via browser SSO and mutate nothing. There are two independent layers, so check for both:
  - Teleport/VPN (`To use the NeetoDeploy CLI you must be authenticated to the NeetoDeploy VPN`) → `tsh login --proxy=teleport.neetodeploy.com:443 --auth=github`
  - NeetoDeploy API session (`API error (401): Couldn't find session`) → `neetodeploy login`
  This does not grant approval for the underlying script — a mutating script still needs its own explicit approval.

## Git Rules
- While creating branches, use github issue number as prefix when available
  example: `100-login-enhancements`
- Do not include github issue number in the commit message or PR title
- Whenever you create a pull request or an issue, show its full link (e.g. `https://github.com/neetozone/neeto-cal-web/pull/123`) in your reply right after creating it, and again in the summary at the end of the task

## Github Pull Request Rules
- Start description with "closes/fixes #{github_issue_number}" whenever it is available
- Keep the description concise
- When PR is created and changes are pushed, run commitlog and print the output
- End the description with a "Claude session details" section containing the `claude --resume {session_uuid}` command inside a collapsed code block. Label it with just the folder name of the session's working directory — the last path segment only, never the full path (e.g. `neetozone`, not `-Users-sandip-Work-neetozone`). Use that folder name, not the repo name — these differ whenever the session was not started from the repo itself:
  ```markdown
  ---
  <details>
  <summary>Claude session details (for Sandip)</summary>

  ```yaml
  # {session_folder_name}   # e.g. neetozone
  claude --resume {session_uuid}
  ```

  </details>
  ```
- If the repo name ends with "-nano" 
  - Add the tag "patch"
  - If JS changes are made, add "frontend" tag
  - If ruby changes are made, add "backend" tag
- If the repo name contains "cli", add the release label matching the change
  - "patch" for bug fixes and backward compatible internal changes
  - "minor" for new commands, flags or other backward compatible features
  - "major" for breaking changes
  - Ask me which one to use when the change does not clearly fall into one

## Backend (Rails/Ruby) rules
- For a new_feature/enhancement ensure proper unit test coverage is added
- For a bug fix, reproduce the bug in an unit test before fixing
- While adding unit test cases, do not add the tests with a new public block after a private block, all the tests should be added before the existing private block
- When a method chain must be broken across lines (e.g. to satisfy Rubocop line length), put the receiver on its own line and lead each chained call with a dot on its own line, including `.deliver_later`. Keep the args of a call like `.with(...)` on a single line when they fit under the limit; only when they don't, break each arg onto its own line under `.with(` and put the closing `)` on its own line aligned with `.with`. Never glue the receiver to `.with(`, and never append a trailing call (e.g. `.deliver_later`) onto another call's line.
  ```ruby
  # Preferred
  Builder
    .with(foo: foo_value, bar: bar_value)
    .transform(first_arg, second_arg)
    .commit

  # Preferred when args must break
  Builder
    .with(
      foo: foo_value,
      baz: baz_value,
      bar: bar_value
    )
    .transform(first_arg, second_arg)
    .commit

  # Avoid
  Builder.with(
    foo: foo_value,
    bar: bar_value)
    .transform(first_arg, second_arg).commit
  ```

## Local testing setup
- To test unreleased engine/nano/gem changes in an app, point the gem at the local checkout with `path:` by editing its existing line in the app's real `Gemfile` (inside its `source` block if it has one) and running `bundle install`, the same way frontend packages are linked with yalc in `package.json`. Never use a separate untracked Gemfile (e.g. `Gemfile.prN` with `BUNDLE_GEMFILE`) or hide the change in `.git/info/exclude`. These `Gemfile`/`Gemfile.lock` edits are temporary and never committed.
- Every app and every worktree uses only its own database. Never point a worktree at another checkout's database or add any shared-database logic, and never insert `schema_migrations` rows or otherwise edit another checkout's database to make it fit.

## Worktrees
- Create, list and remove worktrees only with worktrunk (`wt`), following the `san:worktree` skill. Never use `git worktree add`/`remove` directly, and never run `bin/setup` in a worktree.

## Translation rules (neetozone repos)
- Add, change or remove translation strings only in the `en` locale files (e.g. `config/locales/en.yml`, `app/javascript/src/translations/en.json`).
- Never edit any other locale file, Hindi included, even when changing existing copy leaves outdated text in them; the translation workflow updates the rest.
