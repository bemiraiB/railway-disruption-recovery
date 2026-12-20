# Purpose: inputs of the training-VM stack.
# Inputs:  set with -var or a terraform.tfvars file (see README.md).
# Outputs: variables read by main.tf.
# Example: terraform apply -var project=my-project -var bucket=my-results-bucket

variable "project" {
  description = "Google Cloud project id."
  type        = string
}

variable "zone" {
  description = "Zone of the VM; its region also holds the results bucket."
  type        = string
  default     = "asia-south1-a"
}

variable "bucket" {
  description = "Globally unique name of the results bucket to create."
  type        = string
}

variable "machine_type" {
  description = "VM machine type; c2d-highcpu-56 has 28 physical cores."
  type        = string
  default     = "c2d-highcpu-56"
}

variable "workers" {
  description = "Parallel workers; one per physical core."
  type        = number
  default     = 28
}

variable "git_ref" {
  description = "Branch, tag or commit of the public repository to run."
  type        = string
  default     = "main"
}

variable "repository" {
  description = "Repository to clone on the VM."
  type        = string
  default     = "https://github.com/bemiraiB/railway-disruption-recovery.git"
}

variable "max_run_hours" {
  description = "Hard cutoff: Compute Engine deletes the VM after this many hours whatever happens."
  type        = number
  default     = 6
}

variable "run_id" {
  description = "Name of this run; results go to gs://<bucket>/runs/<run_id>/."
  type        = string
  default     = "full-pipeline"
}
