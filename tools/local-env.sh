# Source from bash. Prefer the optional tools installed beside the repositories.
space_deps="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)/.space-deps"
for space_bin in "$space_deps"/{maven,node,jdk}/bin "$space_deps"/tex/bin/*; do
    if [ -d "$space_bin" ]; then PATH="$space_bin:$PATH"; fi
done
if [ -d "$space_deps/jdk" ]; then export JAVA_HOME="$space_deps/jdk"; fi
export PATH
export MAVEN_OPTS="${MAVEN_OPTS:-} -Dmaven.repo.local=$space_deps/m2"
export npm_config_cache="$space_deps/npm-cache"
export TEXMFVAR="$space_deps/tex-cache"
