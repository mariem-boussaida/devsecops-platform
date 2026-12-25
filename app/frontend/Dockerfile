# Image nginx non-root (port 8080)
FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html style.css app.js chat.js /usr/share/nginx/html/
EXPOSE 8080
USER 101
