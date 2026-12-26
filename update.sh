#!/bin/sh
# Run from the ComfyUI checkout, or pass its path.
set -eu
cd "${1:-.}"
test -f comfy_extras/nodes_train.py || { echo "Select the ComfyUI repository." >&2; exit 1; }
test "$(git branch --show-current)" = develop || { echo "Switch to develop first." >&2; exit 1; }
test -z "$(git status --porcelain)" || { echo "Commit or stash local changes first." >&2; exit 1; }
git fetch upstream master
git merge-base --is-ancestor master upstream/master || { echo "Local master has diverged." >&2; exit 1; }
old=$(git rev-parse HEAD)
git switch master
git merge --ff-only upstream/master
git switch develop
echo "Previous develop: $old"
git rebase master
git log --oneline master..develop
echo "Check dependencies and test before pushing."
