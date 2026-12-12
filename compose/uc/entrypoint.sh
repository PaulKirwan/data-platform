#!/bin/sh
# Unity Catalog container entrypoint for the data-platform compose stack.
# - renders PostgreSQL + S3 configuration from environment (DEC-DP-009 state)
# - compiles the MinIO credential generator extension (DEC-DP-017 notes)
# - starts the UC server with the image classpath plus the extension
#
# Spike-discovered requirements baked in:
#  * UC's property loader drops EMPTY values, so unused per-bucket fields
#    (awsRoleArn/sessionToken) must be non-empty dummies or the per-bucket
#    credential map stays empty.
#  * The static per-bucket generator passes its session token through;
#    MinIO-class stores reject unknown tokens -> custom generator, no token.
#  * Server-side S3 access relies on the AWS SDK env endpoint overrides and
#    virtual-host addressing; the lakehouse answers to lakehouse.lakehouse
#    (MINIO_DOMAIN) so both addressing styles hit the same bucket.
set -e
cd /home/unitycatalog

cat > etc/conf/hibernate.properties <<HIBCFG
hibernate.connection.driver_class=org.postgresql.Driver
hibernate.connection.url=jdbc:postgresql://${UCDB_HOST}:5432/${UCDB_NAME}
hibernate.connection.username=${UCDB_USER}
hibernate.connection.password=${UCDB_PASSWORD}
hibernate.hikari.maximumPoolSize=20
hibernate.hikari.minimumIdle=2
hibernate.hbm2ddl.auto=update
hibernate.show_sql=false
hibernate.archive.autodetection=class
hibernate.use_sql_comments=true
org.hibernate.SQL=INFO
org.hibernate.type.descriptor.sql.BasicBinder=TRACE
HIBCFG

cat > etc/conf/server.properties <<SRVCFG
server.env=dev
server.authorization=${UC_AUTHORIZATION:-disable}
server.authorization-url=${DEX_ISSUER:-http://dex:5556}/auth
server.token-url=${DEX_ISSUER:-http://dex:5556}/token
server.client-id=${UC_SERVER_CLIENT_ID:-unitycatalog}
server.allowed-issuers=${DEX_ISSUER:-http://dex:5556}
server.audiences=*
server.managed-table.enabled=true
server.iceberg-table.enabled=true
server.cookie-timeout=P5D
server.access-token-timeout=PT24H
aws.masterRoleArn=
aws.accessKey=${LAKEHOUSE_ROOT_USER}
aws.secretKey=${LAKEHOUSE_ROOT_PASSWORD}
aws.region=${AWS_REGION}
s3.bucketPath.0=s3://${LAKEHOUSE_BUCKET}
s3.region.0=${AWS_REGION}
s3.awsRoleArn.0=not-used
s3.accessKey.0=${LAKEHOUSE_ROOT_USER}
s3.secretKey.0=${LAKEHOUSE_ROOT_PASSWORD}
s3.sessionToken.0=not-used
s3.credentialGenerator.0=io.unitycatalog.server.service.credential.aws.MinIOStaticCredentialGenerator
SRVCFG

mkdir -p /tmp/ucext
javac -cp "$(cat server/target/classpath)" -d /tmp/ucext \
  /opt/ucext/io/unitycatalog/server/service/credential/aws/MinIOStaticCredentialGenerator.java

exec java -cp "$(cat server/target/classpath):/tmp/ucext" io.unitycatalog.server.UnityCatalogServer
