---
name: pr-approve
description: Approve a pull request on GitHub, either as a plain LGTM or with selected findings from a review report attached as inline comments.
disable-model-invocation: true
argument-hint: "[pr-number-or-url] [finding numbers, e.g. 1,2]"
---

# PR Approve

Submit an `APPROVE` review on a pull request.

## Arguments

- **PR**: a number or URL. If omitted, use the PR reviewed most recently in the conversation, else the PR for the current branch (`gh pr view --json number`).
- **Findings**: numbers from the most recent review report in the conversation (`1,2` or `1-3`, optionally with a note). If none are given, it is a plain approval.

`{author}` is the PR author login with any `app/` prefix removed: `app/neeto-dev-bot` becomes `neeto-dev-bot`.

## Plain approval (no findings)

Submit immediately, with no draft preview:

```bash
gh api repos/<owner>/<repo>/pulls/<N>/reviews --method POST \
  -f commit_id="$(gh pr view <N> --json headRefOid --jq .headRefOid)" \
  -f event=APPROVE -f body="@{author} _a LGTM." --jq '.html_url'
```

Give the user the review URL.

## Approval with findings

Build the inline comments exactly as **san:pr-suggest** does (comment style, line-number lookup on the head SHA, diff-hunk check, payload file, one review with all comments). Only two things differ:

- `"event": "APPROVE"`
- `"body"` is exactly `@{author} _a LGTM. You can merge it after addressing the following.`

Show the draft in chat (the main body, then each comment under a `path:line` heading) and post only after an explicit yes. Re-fetch `headRefOid` before posting, then give the user the review URL.

## Notes

- GitHub rejects approving your own PR (422). Tell the user instead of retrying.
- If the PR is closed or merged, stop and say so.
