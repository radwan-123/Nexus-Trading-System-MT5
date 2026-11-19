set -e
# Native Redis inside WSL (outside Docker) is supported: if it already
# answers PONG, skip the Docker path entirely.
if redis-cli -h 127.0.0.1 ping 2>/dev/null | grep -q PONG; then
  echo 'PONG (native redis already running)'
  exit 0
fi
sudo systemctl start docker
if sudo docker inspect nexus-redis >/dev/null 2>&1; then
  sudo docker update --restart unless-stopped nexus-redis >/dev/null
  running=$(sudo docker inspect -f '{{.State.Running}}' nexus-redis)
  if [ "$running" != "true" ]; then sudo docker start nexus-redis >/dev/null; fi
else
  cd '/mnt/d/Nexus-Trading-System-MT5_CLEAN'
  sudo docker compose up -d redis
  sudo docker update --restart unless-stopped nexus-redis >/dev/null
fi
# docker start returns before Redis finishes loading its AOF (a cold load
# after boot takes ~15s), so wait for readiness instead of racing the ping.
for i in $(seq 1 30); do
  if out=$(sudo docker exec nexus-redis redis-cli ping 2>/dev/null) && [ "$out" = "PONG" ]; then
    echo "$out"
    exit 0
  fi
  sleep 1
done
echo 'Redis did not answer PONG within 30 seconds' >&2
exit 1