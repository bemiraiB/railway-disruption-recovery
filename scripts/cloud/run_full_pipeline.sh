#!/usr/bin/env bash
# Purpose: run the full controller pipeline (design: Compute) on one large machine.
# Inputs:  WORKERS (default: number of physical cores); a set-up .venv (setup_vm.sh).
# Outputs: results/{train-sweep,schedule,labels,labels-dagger,evaluation}, models/controller-v{0,1},
#          logs/*.log and results/DONE (or results/FAILED) when finished.
# Example: WORKERS=28 nohup bash scripts/cloud/run_full_pipeline.sh > logs/pipeline.log 2>&1 &
set -euo pipefail
mkdir -p logs results models
trap 'touch results/FAILED' ERR
W=${WORKERS:-$(lscpu -p=CORE | grep -v '^#' | sort -u | wc -l)}
SCHEDULE_WORKERS=$(( W / 3 ))
LABEL_WORKERS=$(( W - SCHEDULE_WORKERS ))
R=".venv/bin/python -m rail_recovery.experiments.cli"
stamp() { echo "$(date -u +%H:%M:%S) $*"; }

stamp "training sweep on $W workers"
$R sweep --config configs/sweeps/train.yaml --output results/train-sweep --workers "$W" --no-plot

stamp "schedule fit ($SCHEDULE_WORKERS workers) alongside labels ($LABEL_WORKERS workers)"
$R fit-schedule --config configs/schedule/train.yaml --output results/schedule \
  --workers "$SCHEDULE_WORKERS" --num-scenarios 10 --sweeps 1 > logs/schedule.log 2>&1 &
SCHEDULE_PID=$!

$R labels --config configs/labels/train.yaml --output results/labels --workers "$LABEL_WORKERS"
$R train --labels results/labels/labels.csv --output models/controller-v0
stamp "DAgger round"
$R labels --config configs/labels/dagger.yaml --output results/labels-dagger --workers "$LABEL_WORKERS"
$R train --labels results/labels/labels.csv results/labels-dagger/labels.csv \
  --output models/controller-v1

wait "$SCHEDULE_PID"
stamp "evaluation on $W workers"
$R evaluate --config configs/evaluation/test.yaml --output results/evaluation --workers "$W"
stamp "done"
touch results/DONE
