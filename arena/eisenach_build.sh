#!/bin/sh
# Builds Görög's eisenach agent (2nd at the NeurIPS 2018 Pommerman team
# competition, MIT licence) into build/eisenach/libeisenach.dylib, a dev-only
# sparring partner. Commit acd0c27 is the source of the published 2018 image.
set -eu
COMMIT=acd0c27
HERE=$(cd "$(dirname "$0")" && pwd)
OUT="$(dirname "$HERE")/build/eisenach"
SRC="$OUT/pommerman_cpp"
OMP=$(brew --prefix libomp)

mkdir -p "$OUT"
[ -d "$SRC" ] || git clone -q https://github.com/gorogm/pommerman_cpp.git "$SRC"
git -C "$SRC" checkout -q "$COMMIT"
git -C "$SRC" checkout -q -- src
# clang rejects this non-standard directive; GCC ignored it.
sed -i '' '/^#pragma omp set_dynamic(0)$/d' "$SRC"/src/agents/*.cpp

cd "$SRC"
clang++ -std=c++17 -O3 -fPIC -shared -DTIME_LIMIT_ON \
  -D_LIBCPP_ENABLE_CXX17_REMOVED_RANDOM_SHUFFLE \
  '-D__glibcxx_assert(x)=assert(x)' -include cassert \
  -Wno-invalid-specialization \
  -Xpreprocessor -fopenmp -I"$OMP/include" -L"$OMP/lib" -lomp \
  -Isrc/agents -Isrc/bboard \
  src/agents/basic_agents.cpp src/agents/eisenach_agent.cpp src/agents/simple_agent.cpp \
  src/agents/berlin_agent.cpp src/agents/cologne_agent.cpp src/agents/dortmund_agent.cpp \
  src/agents/uint128_t.cpp src/bboard/bboard.cpp \
  src/bboard/environment.cpp src/bboard/step.cpp src/bboard/step_utility.cpp \
  src/bboard/strategy.cpp \
  -o "$OUT/libeisenach.dylib"
echo "built $OUT/libeisenach.dylib"
