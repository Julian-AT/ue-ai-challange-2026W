#!/bin/sh
# Builds Görög's frankfurt agent (NeurIPS 2019 Pommerman winner, MIT licence)
# into build/frankfurt/libpommerman.dylib for use as a dev-only sparring partner.
# The three source edits only make the GCC-era code compile with clang/libc++.
set -eu
COMMIT=33253a8
HERE=$(cd "$(dirname "$0")" && pwd)
OUT="$(dirname "$HERE")/build/frankfurt"
SRC="$OUT/pommerman_cpp"
OMP=$(brew --prefix libomp)

mkdir -p "$OUT"
[ -d "$SRC" ] || git clone -q https://github.com/gorogm/pommerman_cpp.git "$SRC"
git -C "$SRC" checkout -q "$COMMIT"
git -C "$SRC" checkout -q -- src
# clang rejects this non-standard directive; GCC ignored it.
sed -i '' '/^#pragma omp set_dynamic(0)$/d' "$SRC/src/agents/frankfurt_agent.cpp" "$SRC/src/agents/gottingen_agent.cpp"

cd "$SRC"
clang++ -std=c++17 -O3 -fPIC -shared -DTIME_LIMIT_ON \
  -D_LIBCPP_ENABLE_CXX17_REMOVED_RANDOM_SHUFFLE \
  '-D__glibcxx_assert(x)=assert(x)' -include cassert \
  -Wno-invalid-specialization \
  -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp \
  -Iinclude \
  src/agents/basic_agents.cpp src/agents/frankfurt_agent.cpp src/agents/gottingen_agent.cpp \
  src/agents/simple_agent.cpp include/uint128_t.cpp src/bboard/bboard.cpp \
  src/bboard/environment.cpp src/bboard/step.cpp src/bboard/step_utility.cpp \
  src/bboard/strategy.cpp \
  -o "$OUT/libpommerman.dylib"
echo "built $OUT/libpommerman.dylib"
