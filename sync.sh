#!/bin/bash
set -euo pipefail

DOTFILES="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DOTFILES"

# Pull latest changes
if [ "${SKIP_PULL:-}" != "1" ]; then
  echo "Pulling latest changes..."
  git pull --rebase --autostash
fi

# Update Homebrew and install new items (skip Gatekeeper quarantine on casks)
echo "Updating Homebrew packages..."
export HOMEBREW_CASK_OPTS="--no-quarantine"
brew update
"$DOTFILES/local-tap.sh"
brew bundle --file="$DOTFILES/Brewfile"
brew cleanup

# --no-quarantine above is only honored on fresh cask installs, not upgrades,
# so updated apps get re-quarantined. Strip the top-level attr (the one
# Gatekeeper checks) so it stops prompting. Needs App Management permission
# for this terminal, which Homebrew cask installs already require.
for app in /Applications/*.app; do
  xattr -d com.apple.quarantine "$app" 2>/dev/null || true
done

# Re-stow all packages
echo "Re-stowing packages..."
for pkg in packages/*/; do
  stow -d packages -t "$HOME" --no-folding -R "$(basename "$pkg")"
done

echo "Generating Claude settings..."
"$DOTFILES/claude-settings.sh"

echo "Updating Claude san plugin..."
claude plugin update san@san-local >/dev/null || echo "  san plugin update failed; run: claude plugin update san@san-local"

# Update oh-my-zsh plugins and theme
ZSH_CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"
echo "Updating oh-my-zsh plugins..."
for dir in \
  "$ZSH_CUSTOM/themes/powerlevel10k" \
  "$ZSH_CUSTOM/plugins/zsh-autosuggestions" \
  "$ZSH_CUSTOM/plugins/zsh-syntax-highlighting"; do
  [ -d "$dir" ] && git -C "$dir" pull --quiet 2>/dev/null || true
done

# Apply macOS and app defaults
echo "Applying defaults..."
source "$DOTFILES/macos.sh"
source "$DOTFILES/configs/calendr/defaults.sh"
source "$DOTFILES/configs/maccy/defaults.sh"
mkdir -p "$HOME/Library/Application Support/com.nuebling.mac-mouse-fix"
cp "$DOTFILES/configs/mac-mouse-fix/config.plist" "$HOME/Library/Application Support/com.nuebling.mac-mouse-fix/config.plist"

# iTerm2 dynamic profiles
if compgen -G "$DOTFILES/configs/iterm2/*.json" > /dev/null; then
  ITERM_DYN_DIR="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
  mkdir -p "$ITERM_DYN_DIR"
  for f in "$DOTFILES"/configs/iterm2/*.json; do
    ln -sfn "$f" "$ITERM_DYN_DIR/$(basename "$f")"
  done
  if [ -f "$DOTFILES/configs/iterm2/Default.json" ]; then
    DEFAULT_GUID=$(python3 -c "import json; print(json.load(open('$DOTFILES/configs/iterm2/Default.json'))['Profiles'][0]['Guid'])")
    defaults write com.googlecode.iterm2 "Default Bookmark Guid" -string "$DEFAULT_GUID"
  fi
fi

# Muxy: terminal rendering in the Ghostty config it reads from Application Support
if [ -f "$DOTFILES/configs/muxy/ghostty.conf" ]; then
  MUXY_DIR="$HOME/Library/Application Support/Muxy 2"
  mkdir -p "$MUXY_DIR"
  ln -sfn "$DOTFILES/configs/muxy/ghostty.conf" "$MUXY_DIR/ghostty.conf"
fi
"$DOTFILES/configs/muxy/keymap.sh"

# RemoveMacAI profile: macOS only installs profiles after approval in System Settings
if [ -f "$DOTFILES/configs/removemacai/RemoveMacAI.mobileconfig" ] && \
   [ ! -f "/Library/Managed Preferences/io.github.omlahore.removemacai.plist" ]; then
  echo "Opening RemoveMacAI profile — approve it in System Settings → General → Device Management"
  open "$DOTFILES/configs/removemacai/RemoveMacAI.mobileconfig"
  sleep 1
  open "x-apple.systempreferences:com.apple.Profiles-Settings.extension"
fi

echo "Dotfiles synced."
