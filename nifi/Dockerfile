FROM apache/nifi:1.28.1

USER root

RUN mkdir -p /opt/nifi/nifi-current/drivers && \
    curl -fsSL https://jdbc.postgresql.org/download/postgresql-42.7.4.jar \
      -o /opt/nifi/nifi-current/drivers/postgresql-42.7.4.jar && \
    chown -R nifi:nifi /opt/nifi/nifi-current/drivers

USER nifi
