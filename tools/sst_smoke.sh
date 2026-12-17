#!/usr/bin/env bash
# Run a documented positive SST integration test on a disposable checkout.
set -euo pipefail
expdir=$(cd "$(dirname "$0")/.." && pwd -P)
workdir=$(dirname "$expdir")
sha=3c3c7f71b42cc21138427ff92c8132f891a31273
src="$workdir/.space-deps/iotauth-$sha"
mkdir -p "$(dirname "$src")"
if [ ! -e "$src" ]; then
  git clone --no-checkout https://github.com/iotauth/iotauth.git "$src"
  git -C "$src" checkout --detach "$sha"
fi
if [ "$(git -C "$src" rev-parse HEAD)" != "$sha" ]; then
  printf '%s\n' "Existing checkout at $src is on another revision. Use a separate checkout or restore the intended pin." >&2
  exit 2
fi
printf 'SST checkout %s, revision %s\n' "$src" "$sha"
cd "$src/examples/scripts"
bash ./run_integration_test.sh --client node --server node
