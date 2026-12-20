# Purpose: values printed after terraform apply.
# Inputs:  resources in main.tf.
# Outputs: where results land and how to watch the run.
# Example: terraform output results_uri

output "results_uri" {
  description = "Where the run uploads out.tgz and its log."
  value       = "gs://${google_storage_bucket.results.name}/runs/${var.run_id}/"
}

output "watch_log" {
  description = "Command to follow the run's log while the VM exists."
  value       = "gcloud compute ssh ${google_compute_instance.runner.name} --zone ${var.zone} --command 'sudo tail -f /var/log/rail-pipeline.log'"
}
