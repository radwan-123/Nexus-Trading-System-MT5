set -e
sudo systemctl start docker
if sudo docker inspect nexus-redis >/dev/null 2>&1; then
  running=$(sudo docker inspect -f '{{.State.Running}}' nexus-redis)
  if [ "$running" = "true" ]; then sudo docker stop nexus-redis; else echo "Redis container already stopped"; fi
else
  echo "Redis container not found; no data was removed"
fi