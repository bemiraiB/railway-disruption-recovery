# Run in the cloud

The full pipeline needs about 65 CPU-hours. On a 28-core cloud machine that is about three hours.

## With Terraform (recommended)

The machine is described in `infra/terraform/`. It runs the pipeline at boot, uploads the
results to a storage bucket and then **deletes itself**; a hard cutoff stops it in any case.

```bash
cd infra/terraform
terraform init
terraform apply -var project=YOUR_PROJECT -var zone=asia-south1-a -var bucket=YOUR_BUCKET
# ... about three hours later the VM is gone; fetch the results:
gcloud storage cp -r gs://YOUR_BUCKET/runs/<run-id> ../../cloud-results/
terraform destroy   # removes the bucket's IAM binding and any leftovers
```

## With the script

`scripts/cloud/gcp_run.sh` does the same from your computer with `gcloud`: it creates the VM,
uploads the code, runs the pipeline, copies the results back and deletes the VM even on failure.

```bash
PROJECT=YOUR_PROJECT ZONE=asia-south1-a WORKERS=28 bash scripts/cloud/gcp_run.sh
```

!!! warning "Cost"
    Cloud machines are billed by the second while they exist. Both paths delete the machine at
    the end, but check the console if a run is interrupted.
