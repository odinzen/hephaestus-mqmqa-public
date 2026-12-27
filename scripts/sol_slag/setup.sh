#!/bin/bash
# Login node, after every upload (safe to rerun): Python env, engine build in every tree, smoke test.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/sol_config.sh"
results="$(dirname "$here")/${NAME}-results"
mkdir -p "$results/logs"
module purge 2>/dev/null || true
module load mamba/latest
if ! conda env list | grep -q "^${CONDA_ENV} "; then
  mamba create -y -n "$CONDA_ENV" -c conda-forge python=3.11 numpy scipy cffi espei
fi
source activate "$CONDA_ENV"
# Fe-O reads the SGTE unary data from espei.refdata
python -c "import espei" 2>/dev/null || mamba install -y -n "$CONDA_ENV" -c conda-forge espei
py="$(command -v python)"
echo "$py" > "$results/env_python.txt"
for t in "$here"/trees/*/; do
  (cd "$t" && gcc -O2 -std=c11 -fPIC -shared -Isrc -o python/mqmqa/libmqmqa.so src/*.c -lm 2>> "$results/logs/build_warnings.txt")
done
cd "$here/trees/h795"
"$py" -c "import sys; sys.path.insert(0, 'python'); import mqmqa; db = mqmqa.Database.read('data/slag5/CaO-FeO-MgO-Al2O3-SiO2.dat'); print('engine OK,', len(db.phase_names), 'phases')"
echo "SETUP DONE, $(grep -cv '^#' "$here/jobs.txt") jobs, results go to $results"
