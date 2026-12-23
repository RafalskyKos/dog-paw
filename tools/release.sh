#!/bin/bash
# Usage: tools/release.sh v0.3 "summary". Work must be committed first. Creates tag + GitHub release with all files as a backup.
set -euo pipefail
cd "$(dirname "$0")/.."
V=$1; NOTE=$2
[ -z "$(git status --porcelain)" ] || { echo "Commit first"; exit 1; }
git rev-parse -q --verify "refs/tags/$V" >/dev/null && { echo "$V already exists"; exit 1; }
T=$(mktemp -d); (cd out && zip -qr "$T/sprite-paw-$V.zip" stl step sprite_leg.blend how_it_works.mp4 render geometry_report.json)
git tag -a "$V" -m "$NOTE"; git push -q origin HEAD "$V"
gh release create "$V" "$T/sprite-paw-$V.zip" --prerelease --title "$V" --notes "$NOTE Компьютерная модель, на собаку не надевать."
