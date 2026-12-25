FROM nginx/nginx-unprivileged:alpine
USER root
RUN apk update && apk upgrade --no-cache
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html style.css app.js chat.js /usr/share/nginx/html/
EXPOSE 8080
USER 101