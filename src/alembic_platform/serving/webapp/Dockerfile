# BaaS web application (CNT-WEBAPP): static SPA served by nginx.
# Runtime Supabase URL and publishable anon key are injected by entrypoint.sh
# from the compose environment; no API keys are baked into the image.
FROM nginx:1.29.8-alpine

COPY public/ /usr/share/nginx/html/
COPY entrypoint.sh /opt/webapp-entrypoint.sh
RUN chmod +x /opt/webapp-entrypoint.sh

EXPOSE 80
ENTRYPOINT ["/opt/webapp-entrypoint.sh"]
