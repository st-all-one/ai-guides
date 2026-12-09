
- **Binary / shell**: `ZO_ROOT_USER_EMAIL=root@example.com ./openobserve`
- **Docker**: `docker run -e ZO_ROOT_USER_EMAIL=root@example.com ...`
- **Kubernetes (Helm)**: set under `config:` or `auth:` in `values.yaml` (see [HA deployment](../deployment/ha-deployment.md)).

## Basic Configuration
| Environment Variable | Default Value | Description |
|---------------------|---------------|-------------|
| ZO_ROOT_USER_EMAIL | - | Email ID of the root user. |
| ZO_ROOT_USER_PASSWORD | - | Password for the root user. |
| ZO_LOCAL_MODE | true | If local mode is set to true, OpenObserve becomes single node deployment.If it is set to false, it indicates cluster mode deployment which supports multiple nodes with different roles. For local mode one needs to configure SQLite DB, for cluster mode one needs to configure PostgreSQL. |
| ZO_LOCAL_MODE_STORAGE | disk | Applicable only for local mode. By default, local disk is used as storage. OpenObserve supports both disk and S3 in local mode. |
