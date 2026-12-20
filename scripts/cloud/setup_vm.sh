#!/usr/bin/env bash
# Purpose: prepare a fresh Ubuntu 22.04 VM to run the experiment pipeline.
# Inputs:  the repository unpacked in the current directory.
# Outputs: a Python 3.11 virtual environment in .venv with the package and C++ core built.
# Example: bash scripts/cloud/setup_vm.sh
set -euo pipefail
sudo apt-get update -qq
sudo apt-get install -y -qq build-essential curl git > /dev/null
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python --no-deps -r requirements.txt
.venv/bin/python -c "import rail_recovery._lns_core, flatland, sklearn; print('setup ok')"
