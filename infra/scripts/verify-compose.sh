#!/usr/bin/env bash
set -Eeuo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
compose_file="$repo_root/infra/compose.yaml"
env_file="$repo_root/.env"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI is required." >&2
  exit 1
fi
if [[ ! -f "$env_file" ]]; then
  echo "Missing .env. Copy .env.example to .env and replace the local placeholders first." >&2
  exit 1
fi

compose=(docker compose --env-file "$env_file" -f "$compose_file")
wait_healthy() {
  local service="$1"
  local timeout_seconds="${2:-300}"
  local deadline=$((SECONDS + timeout_seconds))
  local container_id state

  while (( SECONDS < deadline )); do
    container_id="$("${compose[@]}" ps -q "$service")"
    if [[ -n "$container_id" ]]; then
      state="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$container_id")"
      if [[ "$state" == "healthy" ]]; then
        return 0
      fi
      if [[ "$state" == "unhealthy" || "$state" == "exited" ]]; then
        "${compose[@]}" logs "$service" >&2
        echo "Service $service entered state $state." >&2
        return 1
      fi
    fi
    sleep 2
  done

  "${compose[@]}" logs "$service" >&2
  echo "Timed out waiting for $service to become healthy." >&2
  return 1
}

wait_completed() {
  local service="$1"
  local timeout_seconds="${2:-120}"
  local deadline=$((SECONDS + timeout_seconds))
  local container_id state exit_code

  while (( SECONDS < deadline )); do
    container_id="$("${compose[@]}" ps --all -q "$service")"
    if [[ -n "$container_id" ]]; then
      state="$(docker inspect --format '{{.State.Status}}' "$container_id")"
      if [[ "$state" == "exited" ]]; then
        exit_code="$(docker inspect --format '{{.State.ExitCode}}' "$container_id")"
        if [[ "$exit_code" == "0" ]]; then
          return 0
        fi
        "${compose[@]}" logs "$service" >&2
        echo "One-shot service $service exited with code $exit_code." >&2
        return 1
      fi
    fi
    sleep 2
  done

  "${compose[@]}" logs "$service" >&2
  echo "Timed out waiting for $service to complete." >&2
  return 1
}

wait_running() {
  local service="$1"
  local timeout_seconds="${2:-120}"
  local deadline=$((SECONDS + timeout_seconds))
  local container_id state

  while (( SECONDS < deadline )); do
    container_id="$("${compose[@]}" ps -q "$service")"
    if [[ -n "$container_id" ]]; then
      state="$(docker inspect --format '{{.State.Status}}' "$container_id")"
      if [[ "$state" == "running" ]]; then
        return 0
      fi
      if [[ "$state" == "exited" || "$state" == "dead" ]]; then
        "${compose[@]}" logs "$service" >&2
        echo "Service $service entered state $state." >&2
        return 1
      fi
    fi
    sleep 2
  done

  "${compose[@]}" logs "$service" >&2
  echo "Timed out waiting for $service to run." >&2
  return 1
}

echo "Checking Compose configuration..."
"${compose[@]}" config --quiet

echo "Starting infrastructure..."
"${compose[@]}" up -d --build
wait_healthy postgres
wait_healthy redis
wait_healthy minio
wait_completed minio-init
wait_healthy keycloak 600
wait_healthy ai-service
wait_running ai-worker
wait_running ai-beat

echo "Checking PostgreSQL connectivity and pgvector..."
"${compose[@]}" exec -T postgres sh -ec '
  pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT extname FROM pg_extension" | grep -qx vector
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d keycloak -Atc "SELECT 1" | grep -qx 1
'

echo "Checking Redis connectivity..."
"${compose[@]}" exec -T redis sh -ec '
  test "$(redis-cli --no-auth-warning -a "$REDIS_PASSWORD" ping)" = PONG
  redis-cli --no-auth-warning -a "$REDIS_PASSWORD" set foundation-persistence-check ok >/dev/null
'

echo "Checking MinIO connectivity and documents bucket..."
"${compose[@]}" run --rm --no-deps minio-init ls local/documents >/dev/null

echo "Checking Keycloak OIDC discovery..."
"${compose[@]}" run --rm --no-deps --entrypoint curl minio-init \
  --fail --silent --show-error \
  http://keycloak:8080/realms/enterprise-rag/.well-known/openid-configuration \
  >/dev/null

echo "Restarting services to verify persistent data..."
"${compose[@]}" restart postgres redis minio keycloak >/dev/null
wait_healthy postgres
wait_healthy redis
wait_healthy minio
wait_healthy keycloak 600

"${compose[@]}" exec -T postgres sh -ec '
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT extname FROM pg_extension" | grep -qx vector
'
"${compose[@]}" exec -T redis sh -ec '
  test "$(redis-cli --no-auth-warning -a "$REDIS_PASSWORD" get foundation-persistence-check)" = ok
  redis-cli --no-auth-warning -a "$REDIS_PASSWORD" del foundation-persistence-check >/dev/null
'
"${compose[@]}" run --rm --no-deps minio-init ls local/documents >/dev/null

echo "Infrastructure connectivity and persistence checks passed. Services remain running."
