#!/bin/sh
# Render the runtime browser config from the environment, then start nginx.
set -eu

: "${SUPABASE_ANON_KEY:?SUPABASE_ANON_KEY is required}"
SUPABASE_URL="${SUPABASE_URL:-http://127.0.0.1:54321}"

cat > /usr/share/nginx/html/config.js <<EOF
window.__PLATFORM_BAAS_CONFIG__ = {
  supabaseUrl: "${SUPABASE_URL}",
  supabaseAnonKey: "${SUPABASE_ANON_KEY}",
  appName: "BaaS Web App"
};
EOF
chmod 644 /usr/share/nginx/html/config.js

exec nginx -g 'daemon off;'
