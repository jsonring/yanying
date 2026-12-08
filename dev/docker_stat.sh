#!/bin/bash
echo "=== containers ==="
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}' 2>&1
echo "=== images ==="
docker images 2>&1
echo "=== volumes ==="
docker volume ls 2>&1