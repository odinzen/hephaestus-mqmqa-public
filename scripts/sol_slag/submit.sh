#!/bin/bash
# One array task per line of jobs.txt, CPUS cores each. A job that already finished is skipped.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
source "$here/sol_config.sh"
results="$(dirname "$here")/${NAME}-results"
n=$(grep -cv '^\s*\(#\|$\)' "$here/jobs.txt")
sbatch --parsable --account="$ACCOUNT" --partition="$PARTITION" --qos="$QOS" \
  --nodes=1 --ntasks=1 --cpus-per-task="$CPUS" --mem="$MEM" --time="$TIME" --array=1-"$n" \
  --job-name=heph-slag -o "$results/logs/%x_%A_%a.log" \
  --export=ALL,PKG="$here",RESULTS="$results" "$here/run_job.slurm"
