#!/bin/bash
# Array body: line SLURM_ARRAY_TASK_ID of jobs.txt is "<name> <tree> <working directory> <command>".
set -euo pipefail
read -r name tree wd cmd <<< "$(grep -v '^\s*\(#\|$\)' "$PKG/jobs.txt" | sed -n "${SLURM_ARRAY_TASK_ID}p")"
if [ -f "$RESULTS/$name.DONE" ]; then echo "STATUS $name: already done, skipped"; exit 0; fi
py=$(cat "$RESULTS/env_python.txt")
export LD_LIBRARY_PATH="$(dirname "$(dirname "$py")")/lib:${LD_LIBRARY_PATH:-}"
export OMP_NUM_THREADS=1
cmd=${cmd//CPUS/${SLURM_CPUS_PER_TASK:-1}}
cd "$PKG/trees/$tree/$wd"
echo "start $(date) on $(hostname), ${SLURM_CPUS_PER_TASK:-1} cpus: $name in $tree/$wd: $cmd"
"$py" $cmd > "$RESULTS/$name.out" 2>&1
touch "$RESULTS/$name.DONE"
echo "STATUS $name: JOB DONE $(date)"
