FROM maven:3.9.9-eclipse-temurin-17 AS build
WORKDIR /src
COPY pom.xml ./
COPY gateway-service/ gateway-service/
COPY learning-service/ learning-service/
COPY profile-service/ profile-service/
COPY content-service/ content-service/
RUN --mount=type=cache,target=/root/.m2 mvn -B -ntp -Dmaven.test.skip=true package && \
    mkdir /jars && for module in gateway learning profile content; do cp "$module-service"/target/*-SNAPSHOT.jar "/jars/$module.jar"; done

FROM eclipse-temurin:17-jre-jammy AS service
ARG RW_BUILD_REVISION=unknown
LABEL org.opencontainers.image.revision="$RW_BUILD_REVISION"
WORKDIR /app
COPY --from=build /jars/ /app/
COPY deploy/compose/run-service.sh deploy/compose/http-status.sh /app/
USER 10001:10001
ENTRYPOINT ["bash","/app/run-service.sh"]

FROM apache/skywalking-java-agent:9.6.0-java17 AS agent
FROM service AS observed
USER root
COPY --from=agent /skywalking/agent/ /tmp/sw-dist/
COPY deploy/compose/agent.config /tmp/agent.config
RUN set -eu; cd /tmp/sw-dist; for role in gateway learning profile content; do \
      d="/opt/apm/$role"; mkdir -p "$d/config" "$d/plugins"; cp skywalking-agent.jar "$d/"; cp /tmp/agent.config "$d/config/agent.config"; \
      case "$role" in gateway) cp optional-plugins/apm-spring-cloud-gateway-4.x-plugin-9.6.0.jar "$d/plugins/";; \
      *) cp plugins/tomcat-10x-plugin-9.6.0.jar "$d/plugins/";; esac; \
      if [ "$role" = learning ]; then cp bootstrap-plugins/apm-jdk-http-plugin-9.6.0.jar "$d/plugins/"; fi; done; \
    rm -r /tmp/sw-dist
USER 10001:10001
ENV RENTWISE_AGENT=true
