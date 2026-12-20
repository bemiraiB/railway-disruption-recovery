# Training VM as code

Terraform for a one-shot Google Compute Engine VM that runs the full pipeline
(`scripts/cloud/run_full_pipeline.sh`) and cleans up after itself.

* The VM clones the public repository at `git_ref`, builds it and runs every stage on
  `workers` processes.
* At the end, success or failure, it uploads `out.tgz` (results, models, logs) and its log to
  `gs://<bucket>/runs/<run_id>/` and **deletes itself and its disk**.
* **Hard cutoff:** Compute Engine deletes the VM after `max_run_hours` (default 6) even if the
  script hangs.
* A dedicated service account may only write to the results bucket and delete VMs.

```bash
terraform init
terraform apply -var project=YOUR_PROJECT -var bucket=YOUR_UNIQUE_BUCKET -var git_ref=main
gcloud storage cp gs://YOUR_UNIQUE_BUCKET/runs/full-pipeline/out.tgz .
terraform destroy   # removes the service account and bindings; the bucket must be emptied first
```

For another run, change `run_id` (`-var run_id=second-try`): the VM name and results folder
follow it. Costs are billed per second while the VM exists.
