#!/usr/bin/env bash
echo "docker binary: $(readlink -f "$(command -v docker)")"
echo "DOCKER_HOST=${DOCKER_HOST:-<unset>}"
docker context ls 2>&1 | head -5
echo "--- docker info (selected lines):"
docker info 2>&1 | grep -E 'Name:|Docker Root Dir|Operating System|Server Version|Storage Driver|driver-type|Total Memory' | head -8
echo "--- native engine service:"
systemctl is-active docker 2>&1; systemctl is-enabled docker 2>&1
ls -l /var/run/docker.sock /run/docker.sock 2>&1 | head -3
echo "--- disk:"
df -h / /var/lib/docker 2>/dev/null | head -4
