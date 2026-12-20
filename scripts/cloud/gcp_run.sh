#!/usr/bin/env bash
# Purpose: run the full pipeline on a temporary Google Compute Engine VM, copy the results
#          back, and always delete the VM (and its disk) at the end, even after a failure.
# Inputs:  PROJECT and ZONE (required), MACHINE (default c2d-highcpu-56), WORKERS (default 28),
#          MAX_HOURS (default 6: give up and clean up after this long). gcloud must be signed in.
# Outputs: cloud-results/<vm-name>/{results,models,logs} on this computer; timing in timing.txt.
# Example: PROJECT=my-project ZONE=asia-south1-a bash scripts/cloud/gcp_run.sh
set -uo pipefail
: "${PROJECT:?set PROJECT}" "${ZONE:?set ZONE}"
MACHINE=${MACHINE:-c2d-highcpu-56}
WORKERS=${WORKERS:-28}
MAX_HOURS=${MAX_HOURS:-6}
VM="rail-pipeline-$(date +%Y%m%d-%H%M)"
OUT="cloud-results/$VM"
G="gcloud --project=$PROJECT"
SSH="$G compute ssh $VM --zone=$ZONE --quiet --command"
mkdir -p "$OUT"
log() { echo "$(date +%H:%M:%S) $*" | tee -a "$OUT/timing.txt"; }

cleanup() {
  log "copying results back"
  $SSH "cd repo && tar czf /tmp/out.tgz results models logs" \
    && $G compute scp --zone="$ZONE" --quiet "$VM:/tmp/out.tgz" "$OUT/out.tgz" \
    && tar xzf "$OUT/out.tgz" -C "$OUT"
  log "deleting VM $VM and its disk"
  $G compute instances delete "$VM" --zone="$ZONE" --delete-disks=all --quiet
  log "VM deleted"
}

log "creating $MACHINE VM $VM in $ZONE"
$G compute instances create "$VM" --zone="$ZONE" --machine-type="$MACHINE" \
  --image-family=ubuntu-2204-lts --image-project=ubuntu-os-cloud \
  --boot-disk-size=50GB --boot-disk-type=pd-balanced || { log "VM creation failed"; exit 1; }
trap cleanup EXIT
for _ in $(seq 20); do $SSH true 2>/dev/null && break; sleep 15; done

git archive --format=tar.gz -o "$OUT/source.tgz" HEAD
$G compute scp --zone="$ZONE" --quiet "$OUT/source.tgz" "$VM:/tmp/source.tgz"
$SSH "mkdir -p repo && tar xzf /tmp/source.tgz -C repo && cd repo && bash scripts/cloud/setup_vm.sh" \
  > "$OUT/setup.log" 2>&1 || { log "setup failed, see setup.log"; exit 1; }
log "setup done; starting the pipeline on $WORKERS workers"
# setsid fully detaches the job, so the SSH session returns at once (plink waits otherwise)
timeout 60 $SSH "cd repo && mkdir -p logs && RAIL_RECOVERY_GIT_COMMIT=$(git rev-parse HEAD) WORKERS=$WORKERS setsid nohup bash \
  scripts/cloud/run_full_pipeline.sh > logs/pipeline.log 2>&1 < /dev/null & disown" || true

deadline=$(( $(date +%s) + MAX_HOURS * 3600 ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  sleep 300
  state=$($SSH "cd repo && ls results/DONE results/FAILED 2>/dev/null; tail -1 logs/pipeline.log")
  echo "$(date +%H:%M:%S) $state" >> "$OUT/progress.txt"
  case "$state" in *DONE*) log "pipeline finished"; break ;; *FAILED*) log "pipeline failed"; break ;; esac
done
# cleanup runs on exit: copies results back and deletes the VM
