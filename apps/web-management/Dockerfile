# WEB-EVAL-007: align with docs-site (nginx:1.27-alpine) — same static
# profile, one version to track for CVE bumps via Dependabot.
FROM nginx:1.29-alpine@sha256:5616878291a2eed594aee8db4dade5878cf7edcb475e59193904b198d9b830de

# Copy static files
COPY index.html styles.css /usr/share/nginx/html/
COPY js/ /usr/share/nginx/html/js/
COPY fonts/ /usr/share/nginx/html/fonts/

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# nginx listens on 8080 (unprivileged port — see nginx.conf)
EXPOSE 8080

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
