---
name: session-suggest
description: Use when asked to send PR review findings to the Claude session that created the pull request, instead of posting them on GitHub, so that session starts fixing them.
---

# Session Suggest

Send findings from a review report to the **local Claude session that opened the PR**, as one message it can act on. The receiving session has none of this conversation, so the message must stand on its own.

## Choosing what to send

Arguments select findings from the most recent review report in the conversation, by its numbering:

| Argument | Sends |
|---|---|
| `1,2,4` or `1-3` | Those numbered findings |
| `all` | Every numbered finding and every Tests bullet |
| Numbers plus a note, e.g. `1,2 skip the test nits` | Those findings, adjusted by the note |
| No arguments | Nothing yet: list the report's findings as a numbered one-line summary and ask which to send |

A PR URL or number in the arguments names the PR; otherwise use the PR the report reviewed. When no report exists in the conversation, ask the user for the findings or run san:pr-review first.

## Steps

1. **Read the PR**: `gh pr view <N> -R <owner>/<repo> --json url,body,headRefName,headRefOid`.
2. **Get the session id** from the "Claude session details" block in the body:
   ```bash
   gh pr view <N> -R <owner>/<repo> --json body --jq .body \
     | grep -oE 'claude --resume [0-9a-f-]{36}' | awk '{print $3}'
   ```
   No match → stop and say the PR names no session; offer san:pr-suggest instead.
3. **Find the running session.** Each live session writes `~/.claude/sessions/<pid>.json` with its `sessionId`, `name`, `status`, `cwd` and `pid`:
   ```bash
   for f in ~/.claude/sessions/*.json; do
     jq -r --arg id "<uuid>" 'select(.sessionId == $id) | [.name, .status, .pid, .cwd] | @tsv' "$f"
   done
   ```
   Confirm the process is alive with `kill -0 <pid>`. Then call `ListAgents` and find the row with that name; it also gives your own session's name (the "This session is …" line).
   - **No file, or the pid is dead** → the session is not running. Tell the user to start it and then run this skill again:
     ```bash
     cd <cwd> && claude --resume <uuid>
     ```
     Take `<cwd>` from the first `"cwd"` in `~/.claude/projects/*/<uuid>.jsonl`.
   - **The id is your own session** → stop; there is no one else to send to.
   - **Two `ListAgents` rows share the name** → address it as `name [ref]`, picking the row whose details match.
4. **Write the message** in the shape below.
5. **Send it right away** with `SendMessage` (`to`: the session name). It is a deferred tool: load it with `ToolSearch` `select:SendMessage` first.
6. **Report** the session name it went to, its status, which findings were sent, and that the reply will arrive in this session. A `busy` session reads the message when its current turn ends.

## Message shape

In this order:

1. `Review of <PR url> (head <short sha>, branch <headRefName>) from session "<your session name>". Please work on these findings.`
2. One section per finding, numbered as in the report:
   - Title, plus **verified** or **suspicion** as the report labelled it.
   - `file:line` at the reviewed head commit, and the offending code.
   - What is wrong and what happens because of it, in two or three sentences.
   - Probe output, quoted literally, when the report has it.
   - The fix, as a code block.
   - "Already raised by @x" when the report said so.
3. The closing instructions, verbatim:
   > Check each finding against the code before changing anything, and push back on any you think is wrong. Follow your usual rules for tests, committing and pushing. When done, reply to session "<your session name>" with one line per finding: fixed (with commit), skipped (with why), or disagreed (with why).

## Common mistakes

| Mistake | Result / fix |
|---|---|
| Matching the session by its `ListAgents` ref | Refs are not session-id prefixes. Match the id in `~/.claude/sessions/*.json`, then use its `name`. |
| Guessing between sessions with similar names | Wrong session starts editing another branch. Only send to the one whose `sessionId` matches the PR. |
| "See finding 2 above" or other references to this chat | The receiver can't see this conversation. Restate every finding in full. |
| Line numbers from the base branch | Read them from the head commit you reviewed, and name that commit in the first line. |
| Sending one message per finding | The receiver starts work on the first before the rest arrive. Send them all in one message. |
| Leaving out your session name | The receiver can't reply. Put it in the first line and the closing. |
