#!/usr/bin/env bash
# Run INSIDE Ubuntu WSL, in a terminal you control (it asks for your sudo password):
#   wsl -d Ubuntu -- bash /mnt/d/ple-harness/scripts/install-docker-wsl.sh
# Installs Docker Engine from Docker's official convenience script and adds you to the docker group.
set -euo pipefail
curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
sudo sh /tmp/get-docker.sh
sudo usermod -aG docker "$USER"
# Docker needs systemd in WSL (default on Ubuntu 24.04). Start it now:
sudo systemctl enable --now docker || sudo service docker start
echo "Done. Close this WSL session and open a new one (so the docker group applies), then run: docker run --rm hello-world"
