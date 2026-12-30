FROM node:22-bookworm-slim AS build
WORKDIR /web
COPY frontend/package*.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY frontend/ ./
RUN npm run build

FROM node:22-bookworm-slim AS map-proxy
ARG RW_BUILD_REVISION=unknown
LABEL org.opencontainers.image.revision="$RW_BUILD_REVISION"
WORKDIR /app
COPY frontend/tools/map-proxy.mjs ./
USER node
CMD ["node","map-proxy.mjs"]

FROM nginx:1.28-alpine
ARG RW_BUILD_REVISION=unknown
LABEL org.opencontainers.image.revision="$RW_BUILD_REVISION"
COPY deploy/compose/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist/ /usr/share/nginx/html/
