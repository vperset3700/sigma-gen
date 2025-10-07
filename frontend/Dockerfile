# Multi-stage build pour React
FROM node:20 as build

WORKDIR /ui

# Copier d'abord package.json et package-lock.json
COPY package*.json ./

# Installer les dépendances
RUN npm install

# Copier le reste du code source
COPY . .

# Accepter REACT_APP_BACKEND_URL comme argument de build
ARG REACT_APP_BACKEND_URL
ENV REACT_APP_BACKEND_URL=${REACT_APP_BACKEND_URL}

# Exécuter le build (les variables REACT_APP_* sont incluses dans le build statique)
RUN npm run build

# Étape de déploiement via nginx
FROM nginx:stable-alpine

# Copier les fichiers buildés vers nginx
COPY --from=build /ui/build /usr/share/nginx/html

# Utiliser une configuration nginx pour React Router + reverse proxy
COPY nginx.simple.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
