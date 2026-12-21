#!/bin/sh
# The working system as one archive: everything committed, plus the research ignition model (too large for git).
# The organisers' files and everything under datasets/ are left out. Run from the repository root.
set -e
mkdir -p dist
name=fireline-$(git rev-parse --short HEAD)
rm -rf "dist/$name"
mkdir "dist/$name"
git archive HEAD | tar -x -C "dist/$name"
[ -f data/ignition_research.joblib ] && cp data/ignition_research.joblib "dist/$name/data/"
tar -czf "dist/$name.tar.gz" -C dist "$name"
rm -rf "dist/$name"
sha256sum "dist/$name.tar.gz" | tee "dist/$name.tar.gz.sha256"
