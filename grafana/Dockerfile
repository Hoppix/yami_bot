FROM grafana/grafana-oss:13.0.2

# plugins outside /var/lib/grafana, so the data volume does not keep an old plugin version
ENV GF_PATHS_PLUGINS=/opt/grafana-plugins
USER root
RUN mkdir -p /opt/grafana-plugins && chown grafana /opt/grafana-plugins
USER grafana
RUN grafana cli --pluginsDir /opt/grafana-plugins plugins install frser-sqlite-datasource

COPY provisioning /etc/grafana/provisioning
COPY dashboards /var/lib/grafana-dashboards
