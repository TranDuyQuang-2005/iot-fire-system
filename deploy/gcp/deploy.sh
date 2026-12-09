#!/usr/bin/env bash
set -Eeuo pipefail

if [[ ${EUID} -ne 0 ]]; then
  echo "Run with sudo: sudo bash deploy/gcp/deploy.sh" >&2
  exit 1
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "${script_dir}/../.." && pwd)"
deploy_root=/opt/iot-fire
env_file="${deploy_root}/.env.gcp"
compose_file="${deploy_root}/docker-compose.gcp.yml"
firebase_secret="${deploy_root}/secrets/firebase-service-account.json"
supabase_ca="${deploy_root}/secrets/supabase-root.crt"

install -d -m 0750 "${deploy_root}/secrets"
install -m 0644 "${repo_root}/docker-compose.gcp.yml" "${compose_file}"

if [[ ! -f "${env_file}" ]]; then
  install -m 0600 "${repo_root}/.env.gcp.example" "${env_file}"
  echo "Created ${env_file}. Replace every REPLACE value, then rerun." >&2
  exit 2
fi
chmod 600 "${env_file}"
if grep -Eq '(^|=)REPLACE|\.invalid' "${env_file}"; then
  echo "${env_file} still contains placeholder values." >&2
  exit 2
fi
for secret in "${firebase_secret}" "${supabase_ca}"; do
  if [[ ! -s "${secret}" ]]; then
    echo "Required secret/certificate is missing: ${secret}" >&2
    exit 2
  fi
  chmod 600 "${secret}"
done

docker compose --env-file "${env_file}" -f "${compose_file}" config --quiet
docker compose --env-file "${env_file}" -f "${compose_file}" pull
docker compose --env-file "${env_file}" -f "${compose_file}" up -d --remove-orphans

for attempt in $(seq 1 30); do
  if curl --fail --silent --show-error http://127.0.0.1:8080/health; then
    echo
    docker compose --env-file "${env_file}" -f "${compose_file}" ps
    echo "Backend is healthy. Configure Funnel and copy its real URL from status:"
    echo "  sudo tailscale set --hostname=iot-fire-cloud"
    echo "  sudo tailscale funnel --bg http://127.0.0.1:8080"
    echo "  sudo tailscale funnel status"
    echo "Monitor memory with: docker stats --no-stream && free -h"
    exit 0
  fi
  sleep 4
done

docker compose --env-file "${env_file}" -f "${compose_file}" ps
docker compose --env-file "${env_file}" -f "${compose_file}" logs --tail=100 backend
echo "Backend did not become healthy within 120 seconds." >&2
exit 1

