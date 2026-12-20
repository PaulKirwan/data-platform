# syntax=docker/dockerfile:1
# @arch-id: SYS-DATA-PLATFORM.CNT-DOCS.CMP-SITE
# @arch-id: SYS-DATA-PLATFORM.CNT-DOCS.CMP-WEB
# @arch-rel: REL-DOCS-DOCS-01
# @arch-rel: REL-DOCS-DOCS-02
# @arch-rel: REL-DOCS-DOCS-03

# --- static documentation site ---------------------------------------------
FROM zensical/zensical:0.1.6 AS site-build
WORKDIR /repo
COPY zensical.toml ./
COPY docs ./docs
COPY system.arch.yaml ./system.arch.yaml
COPY scripts/docs/prepare-docs-site.py /opt/docs/prepare_docs_site.py
RUN python3 /opt/docs/prepare_docs_site.py --source /repo --out /repo/build/docs-site
WORKDIR /repo/build/docs-site
RUN zensical build --clean

# --- read-only documentation index for the MCP server ----------------------
FROM python:3.11-slim AS index-build
WORKDIR /repo
RUN pip install --no-cache-dir PyYAML==6.0.2
COPY src/alembic_platform/docs/build_index.py /opt/docs/build_index.py
COPY docs ./docs
COPY system.arch.yaml ./system.arch.yaml
RUN python /opt/docs/build_index.py \
    --docs docs \
    --arch system.arch.yaml \
    --sources docs/connecting/sources.yaml \
    --out /index/docs.db

# --- nginx static runtime --------------------------------------------------
FROM nginx:1.29.8-alpine AS docs
COPY src/alembic_platform/docs/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=site-build /repo/build/docs-site/site /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=6 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1

# --- read-only MCP server --------------------------------------------------
FROM python:3.11-slim AS docs-mcp
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DOCS_DB=/data/docs.db
WORKDIR /app
COPY src/alembic_platform/docs/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY src/alembic_platform/docs/mcp_server.py ./
COPY src/alembic_platform/docs/mcp_smoke.py ./
COPY --from=index-build /index /data
RUN useradd --system --uid 10001 --create-home docs \
    && chown -R docs:docs /app /data
USER docs
EXPOSE 8087
HEALTHCHECK --interval=10s --timeout=3s --retries=6 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8087/health', timeout=2)" || exit 1
CMD ["python", "mcp_server.py"]
