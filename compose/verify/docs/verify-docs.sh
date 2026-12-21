#!/usr/bin/env bash
# Documentation site + MCP verification.
# Builds the docs images, starts the docs services and checks the rendered
# site, the raw D4 artifacts and the MCP tool surface.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT/compose"

PASS=0; FAIL=0
ok()  { echo "  ✓ $1"; PASS=$((PASS+1)); }
bad() { echo "  ✗ $1"; FAIL=$((FAIL+1)); }
step(){ echo "== $1"; }

COMPOSE="docker compose -p data-platform -f docker-compose.yml --profile apps --profile compute"
DOCS_URL="http://127.0.0.1:8086"
MCP_URL="http://127.0.0.1:8087"

check_body() {
  local url="$1" pattern="$2" label="$3" content
  content=$(curl -fsS "$url" 2>/dev/null || true)
  if grep -q "$pattern" <<<"$content"; then
    ok "$label"
  else
    bad "$label"
  fi
}

check_status() {
  local url="$1" label="$2" code
  code=$(curl -sS -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || true)
  if [ "$code" = "200" ]; then
    ok "$label"
  else
    bad "$label (HTTP $code)"
  fi
}

step "build docs images"
if $COMPOSE build docs docs-mcp >/dev/null 2>&1; then
  ok "docs and docs-mcp images built"
else
  bad "docs image build failed"
fi

step "start docs services"
$COMPOSE up -d docs docs-mcp >/dev/null 2>&1 || bad "docs services failed to start"

for _ in $(seq 1 60); do
  curl -fsS "$DOCS_URL/" >/dev/null 2>&1 && break
  sleep 2
done
for _ in $(seq 1 60); do
  curl -fsS "$MCP_URL/health" >/dev/null 2>&1 && break
  sleep 2
done

step "static site"
check_body "$DOCS_URL/" "Alembic" "home page serves"
check_body "$DOCS_URL/" "alembic-logo.png" "site header/favicon use the Alembic platform logo"
check_status "$DOCS_URL/assets/alembic-logo.png" "platform logo asset serves"
check_body "$DOCS_URL/domains/" "Platform domains" "domain guide serves"
check_body "$DOCS_URL/domains/compute/guides/kyuubi/" "Kyuubi SQL gateway" "Kyuubi connection recipe serves"
check_body "$DOCS_URL/domains/serving/guides/lineage-supabase/" "Lineage and Supabase" "lineage and Supabase guide serves"
check_body "$DOCS_URL/start/oss-products/" "Open source products in the platform stack" "open-source product catalog guide serves"
check_body "$DOCS_URL/reference/local-credentials/" "Local reference credentials" "local reference credentials page serves"
check_body "$DOCS_URL/architecture/L3-docs/" "Documentation Site" "compiled docs architecture view serves"
check_body "$DOCS_URL/architecture/L3-docs/" "architecture-diagram" "architecture page embeds the draw.io SVG diagram"
check_body "$DOCS_URL/architecture/L3-docs/" "tabbed-set" "architecture page renders diagram format tabs"
check_body "$DOCS_URL/architecture/L3-docs/" "L3-docs.puml.svg" "architecture page embeds the PlantUML render"
check_body "$DOCS_URL/architecture/L3-docs/" "structurizr-L3-docs.svg" "architecture page embeds the Structurizr render"
check_body "$DOCS_URL/architecture/L3-docs/" '<pre class="mermaid">' "architecture page includes the live Mermaid tab"
check_body "$DOCS_URL/domains/delivery/control-plane/architecture/L1/" "Control plane" "control-plane architecture view serves"
check_status "$DOCS_URL/architecture/L3-docs.puml.svg" "PlantUML SVG render serves"
check_status "$DOCS_URL/architecture/structurizr-L3-docs.svg" "Structurizr SVG render serves"
check_status "$DOCS_URL/architecture/structurizr-L3-docs-key.svg" "Structurizr notation key SVG serves"
check_body "$DOCS_URL/architecture/L2-data/" "L2-data.puml.svg" "L2 filtered view embeds the PlantUML render"
check_status "$DOCS_URL/architecture/L2-data.puml.svg" "L2 PlantUML SVG render serves"
check_status "$DOCS_URL/architecture/structurizr-L2-data.svg" "L2 Structurizr SVG render serves"
check_body "$DOCS_URL/architecture/L2-data.puml" "@enduml" "L2 PlantUML source serves with closing tag"
check_body "$DOCS_URL/architecture/L2-data.dsl" "workspace" "L2 Structurizr DSL source serves"
check_body "$DOCS_URL/architecture/L3-supabase/" "Supabase Application Backend" "compiled Supabase architecture view serves"
check_body "$DOCS_URL/domains/serving/guides/supabase-frontend/" "BaaS web application" "BaaS web application guide serves"
check_body "$DOCS_URL/architecture/L3-webapp/" "BaaS Web Application" "compiled BaaS web app architecture view serves"
check_body "$DOCS_URL/evidence/governance-policy/" "D4 v2.0.0 adoption" "D4 policy evidence page serves"
check_body "$DOCS_URL/evidence/supabase-frontend/" "Supabase BaaS web application" "BaaS web app evidence page serves"
check_status "$DOCS_URL/architecture/L3-docs.svg" "draw.io SVG export serves"
check_body "$DOCS_URL/system.arch.yaml" "SYS-DATA-PLATFORM" "D4 sidecar is published at the site root"
check_body "$DOCS_URL/architecture/L3-docs.mmd" "flowchart" "raw Mermaid artifact serves as text"

step "MCP health"
check_body "$MCP_URL/health" '"status":"ok"' "MCP health endpoint reports ok"
check_body "$MCP_URL/health" '"doc_count":"[1-9]' "MCP index contains documents"

step "MCP Streamable HTTP tool surface"
MCP_OUT=$($COMPOSE run --rm -T --no-deps docs-mcp \
  python mcp_smoke.py "http://docs-mcp:8087/mcp" 2>&1)
if echo "$MCP_OUT" | grep -q "MCP-SMOKE-OK"; then
  ok "MCP client lists tools, searches docs and resolves the docs component"
else
  bad "MCP smoke test failed"
  echo "$MCP_OUT" | tail -20
fi

echo
echo "docs verification: $PASS passed, $FAIL failed"
exit $(( FAIL > 0 ? 1 : 0 ))
