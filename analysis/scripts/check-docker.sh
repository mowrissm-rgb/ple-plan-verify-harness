#!/usr/bin/env bash
id -nG
docker run --rm hello-world 2>&1 | head -6
docker info 2>&1 | grep -E 'Total Memory|CPUs'
