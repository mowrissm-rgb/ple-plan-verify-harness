#!/usr/bin/env bash
echo "== docker info"; docker info 2>&1 | head -12
echo "== docker ps -a"; docker ps -a --format '{{.Names}} {{.Status}}' 2>&1 | head -6
echo "== daemons"; pgrep -a dockerd | cut -c1-140; pgrep -a containerd | cut -c1-140
echo "== desktop/docker mounts"; mount | grep -E 'desktop|docker' | cut -c1-130 | head -6
echo "== read-only mounts of interest"; mount | grep -E ' ro[ ,]' | grep -v -E 'cgroup|proc|sys|devpts|tmpfs' | cut -c1-130 | head -6
