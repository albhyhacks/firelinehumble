#!/bin/sh
# The working system as one archive: everything committed, plus the research ignition model (too large for git).
# The organisers' files and everything under datasets/raw and datasets/processed are left out. Run from the repository root.
# Earlier packages are kept: it stops rather than replace one.
set -e
mkdir -p dist
name=fireline-$(git rev-parse --short HEAD)
if [ -e "dist/$name.tar.gz" ]; then echo "dist/$name.tar.gz exists, left as it is"; exit 1; fi
stage=$(mktemp -d)                 # a new folder of this run; the only thing removed afterwards
mkdir "$stage/$name"
git archive HEAD | tar -x -C "$stage/$name"
if [ -f data/ignition_research.joblib ]; then cp data/ignition_research.joblib "$stage/$name/data/"; fi
tar -czf "dist/$name.tar.gz" -C "$stage" "$name"
rm -rf "$stage"
sha256sum "dist/$name.tar.gz" | tee "dist/$name.tar.gz.sha256"
