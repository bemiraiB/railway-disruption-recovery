# Purpose: a one-shot training VM that runs the full pipeline, uploads the results to a
#          bucket and deletes itself; Compute Engine also deletes it at a hard time limit.
# Inputs:  variables.tf.
# Outputs: a results bucket, a service account and a VM (which removes itself when done).
# Example: terraform apply -var project=my-project -var bucket=my-results-bucket

data "google_project" "this" {}

locals {
  region = join("-", slice(split("-", var.zone), 0, 2))
}

resource "google_storage_bucket" "results" {
  name                        = var.bucket
  location                    = upper(local.region)
  uniform_bucket_level_access = true
  force_destroy               = false

  lifecycle_rule {
    condition { age = 90 }
    action { type = "Delete" }
  }
}

# The VM's identity: may write results and delete VMs in this project, nothing else.
resource "google_service_account" "runner" {
  account_id   = "rail-pipeline-runner"
  display_name = "Railway pipeline training VM"
}

resource "google_storage_bucket_iam_member" "runner_writes_results" {
  bucket = google_storage_bucket.results.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.runner.email}"
}

resource "google_project_iam_member" "runner_deletes_itself" {
  project = data.google_project.this.project_id
  role    = "roles/compute.instanceAdmin.v1"
  member  = "serviceAccount:${google_service_account.runner.email}"
}

resource "google_compute_instance" "runner" {
  name         = "rail-pipeline-${var.run_id}"
  machine_type = var.machine_type
  zone         = var.zone

  boot_disk {
    auto_delete = true
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 50
      type  = "pd-balanced"
    }
  }

  network_interface {
    network = "default"
    access_config {}
  }

  scheduling {
    # Hard cutoff: Compute Engine deletes the VM (and its auto-delete disk) at this limit.
    max_run_duration {
      seconds = var.max_run_hours * 3600
    }
    instance_termination_action = "DELETE"
    provisioning_model          = "STANDARD"
    automatic_restart           = false
    on_host_maintenance         = "TERMINATE"
  }

  service_account {
    email  = google_service_account.runner.email
    scopes = ["cloud-platform"]
  }

  metadata = {
    startup-script = templatefile("${path.module}/startup.sh.tftpl", {
      repository = var.repository
      git_ref    = var.git_ref
      workers    = var.workers
      bucket     = google_storage_bucket.results.name
      run_id     = var.run_id
      zone       = var.zone
    })
  }

  depends_on = [
    google_storage_bucket_iam_member.runner_writes_results,
    google_project_iam_member.runner_deletes_itself,
  ]

  # The VM deletes itself when the run ends; do not let Terraform recreate it.
  lifecycle {
    ignore_changes = all
  }
}
