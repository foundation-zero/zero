# Custom Grafana dockerfile from http://github.com/grafana/grafana/blob/main/packaging/docker/custom/Dockerfile
# Documented here: https://grafana.com/docs/grafana/latest/setup-grafana/configure-docker/
ARG GRAFANA_VERSION="13.3.2@sha256:81556409ba48b2b922e0adb69a2511337d8ba7578f11962eefa6149a2d815101"

FROM grafana/grafana:${GRAFANA_VERSION}

ARG GF_GID="0"

ENV GF_PATHS_PLUGINS="/var/lib/grafana-plugins"

# Users by uid: 0 is root, 472 the grafana user of Grafana's images.
USER 0

RUN mkdir -p "$GF_PATHS_PLUGINS" && \
    chown -R 472:${GF_GID} "$GF_PATHS_PLUGINS"

USER 472

ARG GF_INSTALL_PLUGINS="grafana-metricsdrilldown-app,grafana-lokiexplore-app,grafana-polystat-panel,marcusolsson-treemap-panel,https://github.com/GreptimeTeam/greptimedb-grafana-datasource/releases/download/v3.0.4/info8fcc-greptimedb-datasource.zip;greptimedb-datasource"

RUN if [ ! -z "${GF_INSTALL_PLUGINS}" ]; then \
      OLDIFS=$IFS; \
      IFS=','; \
      set -e ; \
      for plugin in ${GF_INSTALL_PLUGINS}; do \
        IFS=$OLDIFS; \
        if [ "${plugin#*;}" != "$plugin" ]; then \
          pluginUrl="${plugin%%;*}"; \
          pluginInstallFolder="${plugin#*;}"; \
          pluginInstallFolder="${pluginInstallFolder%%;*}"; \
          grafana cli --pluginUrl "${pluginUrl}" --pluginsDir "${GF_PATHS_PLUGINS}" plugins install "${pluginInstallFolder}"; \
        else \
          grafana cli --pluginsDir "${GF_PATHS_PLUGINS}" plugins install "${plugin}"; \
        fi \
      done \
    fi

ENV GF_PLUGINS_PREINSTALL_DISABLED="true"

COPY ./dashboard-provider.yaml /etc/grafana/provisioning/dashboards/dashboard-embedded-provider.yaml
COPY ./dashboards /embedded-dashboards
COPY ./extra /usr/share/grafana/public/extra
