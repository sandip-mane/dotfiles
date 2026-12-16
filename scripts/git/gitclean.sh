# Removes all worktrees with wt (its pre-remove hook drops their databases), then every local branch except the current one
gitclean() {
  local main_dir
  main_dir=$(git worktree list --porcelain | sed -n '1s/^worktree //p')
  [ -n "$main_dir" ] && cd "$main_dir" || return 1

  local worktree
  for worktree in ${(f)"$(git worktree list --porcelain | sed -n 's/^worktree //p' | tail -n +2)"}; do
    wt remove --foreground --force --force-delete --yes "$worktree" || echo "Skipping $worktree: removal failed"
  done
  git worktree prune

  local branches=(${(f)"$(git branch --format='%(refname:short)' | grep -vx "$(git branch --show-current)")"})
  (( ${#branches} )) && git branch -D $branches
}
