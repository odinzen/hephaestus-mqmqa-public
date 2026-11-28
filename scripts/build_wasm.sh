#!/usr/bin/env bash
# Build the WebAssembly engine for the browser calculator.
#
# The same C core (energy terms + ChemSage reader) compiled with emscripten to a
# single self-contained JS file (the .wasm is inlined as base64, SINGLE_FILE=1),
# so the whole engine ships as one asset a static page loads. No server, no
# install. emscripten lives in its own conda env; we invoke it through conda run.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/web"
CONDA="${MQMQA_CONDA:-${USERPROFILE:-$HOME}/miniforge3/Scripts/conda.exe}"
# The conda-forge emscripten config looks for node under Library/bin, but the
# nodejs package installs it in the env root; point NODE_JS at the real binary.
export NODE_JS="${NODE_JS:-${USERPROFILE:-$HOME}/miniforge3/envs/wasm/node.exe}"
mkdir -p "$OUT"

# Export exactly the public API (every MQMQA_API declaration), plus malloc/free for
# marshaling arrays from JS. Generated from the headers so it never drifts.
FUNCS=$(grep -hE 'MQMQA_API' "$ROOT"/src/*.h \
        | grep -oE '(mqmqa|tq|xtdb|vis3d)_[A-Za-z0-9_]+\(' | tr -d '(' | sort -u)
EXPORTS='"_malloc","_free"'
for f in $FUNCS; do EXPORTS="$EXPORTS,\"_$f\""; done

# Each file is compiled with -O2 (LLVM), and the link runs at -O0. The conda-forge
# emscripten 4.0.9 ships a mismatched wasm-opt (binaryen 117 vs expected 123) that rejects
# --enable-bulk-memory-opt, so an optimizing link fails; linking at -O0 skips wasm-opt while
# the code keeps LLVM's optimization. Against the old all -O0 build this runs the 3D view's
# section and liquidus surface 1.7-1.9x faster with bit-identical meshes (-O3 is no faster).
OBJ="$(mktemp -d)"
trap 'rm -rf "$OBJ"' EXIT
for c in mqmqa cs_dat cef gas equil hull equilibrium gem tq xtdb db_write vis3d; do
    "$CONDA" run -n wasm emcc -O2 -std=c11 -Wall -I"$ROOT/src" -c "$ROOT/src/$c.c" -o "$OBJ/$c.o"
done
"$CONDA" run -n wasm emcc \
    -O0 "$OBJ"/*.o \
    -s "EXPORTED_FUNCTIONS=[$EXPORTS]" \
    -s EXPORTED_RUNTIME_METHODS='["ccall","cwrap","UTF8ToString","stringToUTF8","lengthBytesUTF8","getValue","setValue","HEAP32","HEAPU32","HEAPF32","HEAPF64"]' \
    -s ALLOW_MEMORY_GROWTH=1 \
    -s MODULARIZE=1 -s EXPORT_NAME=Hephaestus \
    -s SINGLE_FILE=1 \
    -o "$OUT/hephaestus.js"

echo "built $OUT/hephaestus.js"
# a new engine needs a new URL, or browsers keep serving the cached old one to the new page
"$CONDA" run -n wasm python "$ROOT/scripts/stamp_engine.py"
