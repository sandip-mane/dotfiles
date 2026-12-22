# Opens Claude in the worktree for a branch, pr:N or GitHub issue link, creating it (and a new branch from origin/main) when needed
wtc() {
  local branch="$1"
  [ -n "$branch" ] || { echo "usage: wtc <branch|pr:N|issue-url> [task]"; return 1; }
  shift

  local name="$branch"
  if [[ "$branch" =~ '^https://github\.com/[^/]+/([^/]+)/issues/([0-9]+)' ]]; then
    local url="$branch" repo="${match[1]}" number="${match[2]}"
    local dir=$(_wt_repo_dir "$repo")
    [ -n "$dir" ] || { echo "wtc: no checkout of $repo under ~/Work"; return 1; }
    [ "$(git rev-parse --show-toplevel 2>/dev/null)" = "$dir" ] || cd "$dir" || return 1

    print -P "%F{cyan}◎ Naming worktree for issue %B#$number%b...%f"
    local title body
    title=$(gh issue view "$url" --json title -q .title) || return 1
    body=$(gh issue view "$url" --json body -q .body | head -c 4000)
    local slug=$(claude -p --model haiku --no-session-persistence --tools "" -- \
      "Name a git branch for this GitHub issue in 2 to 4 lowercase words joined by hyphens, at most 30 characters, e.g. api-booking-cutoffs. Reply with the branch name only, nothing else.

Title: $title

Body:
$body" 2>/dev/null | head -1 | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed 's/^-*//; s/-*$//')
    (( ${#slug} >= 3 && ${#slug} <= 30 )) && [[ "$slug" != *-*-*-*-* ]] || slug="issue"
    [ "$slug" = "issue" ] && name="$number - $title" || name="$number - ${slug//-/ }"

    git fetch -q origin || return 1
    branch=$(git for-each-ref --format='%(refname:lstrip=2)' "refs/heads/$number-*" | head -1)
    [ -n "$branch" ] || branch=$(git for-each-ref --format='%(refname:lstrip=3)' "refs/remotes/origin/$number-*" | head -1)
    [ -n "$branch" ] || branch="$number-$slug"
    (( $# )) || set -- "Lets look into $url"
  else
    git fetch -q origin || return 1
  fi

  local create=()
  if [[ "$branch" != pr:* ]] && ! git show-ref --quiet "refs/heads/$branch" "refs/remotes/origin/$branch"; then
    create=(--create --base origin/main)
  fi
  wt switch "$branch" $create --yes -x claude -- --name "$name" "$@"
}

# Removes worktrees and branches already merged into main, dropping their databases, in every repo under ~/Work
wtprune() {
  local repo
  for repo in ~/Work/*/.git(N/:h) ~/Work/*/*/.git(N/:h) ~/Work/*/*/*/.git(N/:h); do
    (( $(git -C "$repo" worktree list | wc -l) > 1 )) || continue
    echo "== ${repo:t}"
    git -C "$repo" fetch -q origin && wt -C "$repo" step prune --foreground --yes "$@"
  done
}

# Main checkout of a repo under ~/Work, by repo name
_wt_repo_dir() {
  local dirs=(~/Work/*/*/$1/.git(N/:h) ~/Work/*/$1/.git(N/:h))
  (( ${#dirs} )) && print -r -- "${dirs[1]}"
}

# Runs claude with the given args in the repo's worktree for a branch or pr:N; in the current directory if the repo isn't cloned
_wt_claude() {
  local repo="$1" target="$2"
  shift 2
  local dir=$(_wt_repo_dir "$repo")
  if [ -z "$dir" ]; then
    claude "$@"
    return
  fi
  (cd "$dir" && git fetch -q origin && wt switch "$target" --no-cd --yes -x claude -- "$@")
}

# Resumes a session where it started, recreating its worktree first if it was removed since
_wt_resume() {
  local session_id="$1" session_cwd="$2" repo="$3" target="$4"
  if [ -n "$session_cwd" ] && [ ! -d "$session_cwd" ] && [ -n "$target" ]; then
    local dir=$(_wt_repo_dir "$repo")
    [ -n "$dir" ] && (cd "$dir" && git fetch -q origin && wt switch "$target" --no-cd --yes >/dev/null)
  fi
  (cd "${session_cwd:-$PWD}" && claude --resume "$session_id")
}
