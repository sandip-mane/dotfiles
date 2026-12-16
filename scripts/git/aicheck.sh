# Starts (or resumes) a named Claude session that checks whether a PR fully fixes a GitHub issue, in the PR's worktree
aicheck() {
  local url="$1"

  if [[ ! "$url" =~ '^https://github\.com/([^/]+)/([^/]+)/issues/([0-9]+)' ]]; then
    echo "usage: aicheck https://github.com/<owner>/<repo>/issues/<number>"
    return 1
  fi

  local repo="${match[2]}" issue_number="${match[3]}" issue_url="$MATCH"
  local hash=$(print -n "aicheck:${match[1]}/${repo}#${issue_number}" | md5)
  local session_id="${hash:0:8}-${hash:8:4}-4${hash:13:3}-a${hash:17:3}-${hash:20:12}"
  local session_files=(~/.claude/projects/*/"${session_id}".jsonl(N))
  local pr_number=$(gh issue view "$issue_url" --json closedByPullRequestsReferences --jq '.closedByPullRequestsReferences[-1].number // empty' 2>/dev/null)
  local target=${pr_number:+pr:$pr_number}

  if (( ${#session_files} )); then
    local session_cwd=$(jq -r 'select(.cwd) | .cwd' "${session_files[1]}" | head -1)
    _wt_resume "$session_id" "$session_cwd" "$repo" "$target"
  else
    local prompt="Investigate the GitHub issue $issue_url: read it with all its comments and linked context, then trace the reported problem in the code to its root cause. \
Find the PR that addresses this issue; if one exists, review it with the /pr-review skill. \
Then verify whether the PR fully resolves the issue: list every scenario the issue describes or implies, mark each as covered or missed by the PR, and call out any edge cases or related code paths it leaves unhandled. \
Do not change any code."
    local args=(--session-id "$session_id" --name "Issue Check #${issue_number}" "$prompt")
    if [ -n "$target" ]; then
      _wt_claude "$repo" "$target" "${args[@]}"
    else
      local dir=$(_wt_repo_dir "$repo")
      (cd "${dir:-$PWD}" && claude "${args[@]}")
    fi
  fi
}
