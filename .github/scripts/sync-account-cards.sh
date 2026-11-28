#!/usr/bin/env bash
# Run on the owner's trusted computer with an existing GitHub CLI session.
set -euo pipefail
umask 077

if [[ $# != 1 || ! $1 =~ ^[A-Za-z0-9-]+$ ]]; then
  echo 'Usage: bash sync-account-cards.sh PROFILE_OWNER' >&2
  exit 2
fi

owner=$1
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
export PYTHONDONTWRITEBYTECODE=1 GH_PROMPT_DISABLED=1
mkdir -- "$scratch/cards"
python3 "$scripts/refresh-account-stats.py" "$owner" --output-dir "$scratch/cards"

# Clone the publication target as data. Only the installed scripts run with the
# owner's session, and only the aggregate cards and their README refs are staged.
for attempt in 1 2 3; do
  checkout="$scratch/profile-$attempt"
  git -c core.hooksPath=/dev/null clone --quiet --depth 1 --branch main \
    "https://github.com/$owner/$owner.git" "$checkout"

  (
    cd -- "$checkout" || exit 1
    test -d assets && test ! -L assets && test ! -L assets/versions && test ! -L README.md || exit 1
    for path in assets/corvo-profile.svg assets/corvo-profile-mobile.svg; do
      test -f "$path" && test ! -L "$path" || exit 1
      cp -- "$scratch/cards/${path##*/}" "$path" || exit 1
    done
    python3 "$scripts/version_cards.py" assets/corvo-profile.svg assets/corvo-profile-mobile.svg || exit 1
    git add -A -- README.md assets/corvo-profile.svg assets/corvo-profile-mobile.svg assets/versions || exit 1

    if git diff --cached --quiet; then
      exit 0
    fi
    git -c core.hooksPath=/dev/null -c user.name='CORVO Stats Sync' \
      -c user.email='stats-sync@corvo.invalid' -c commit.gpgsign=false \
      commit --quiet -m 'chore: refresh account statistics' || exit 1
    git -c core.hooksPath=/dev/null -c credential.helper= \
      -c 'credential.helper=!gh auth git-credential' push origin HEAD:refs/heads/main
  ) && exit 0

  echo "Could not publish on attempt $attempt. Retrying against the latest profile." >&2
done
exit 1
