# Purpose: pin Terraform and the Google provider for the training VM.
# Inputs:  none.
# Outputs: provider configuration used by main.tf.
# Example: terraform init

terraform {
  required_version = ">= 1.6"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project
  zone    = var.zone
}
