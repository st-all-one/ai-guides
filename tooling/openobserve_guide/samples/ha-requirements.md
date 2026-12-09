## High Availability (HA) Mode

HA mode does not support local disk storage. Please refer to [HA Deployment](administration/deployment/ha-deployment.md) for cluster-mode deployment.

**Requirements.** Running OpenObserve in HA mode requires:

- Kubernetes (with Helm) to orchestrate the nodes
- Object storage (Amazon S3, GCS, MinIO, RustFS, or Azure Blob) for parquet files
- PostgreSQL for metadata
- NATS for cluster coordination
- At least one node of each type (Router, Ingester, Compactor, Querier, Scheduler)

<img src="images/arch-ha.webp" alt="HA architecture using NATS and s3" width="80%">

In OpenObserve HA mode, the following node types can be scaled horizontally to accommodate higher traffic:

- Router
- Querier
- Ingester
- Compactor
- Scheduler

HA mode uses NATS as a cluster coordinator as well as for cluster events and storing the nodes' information.

It uses PostgreSQL to store metadata, such as the organization, users, functions, alert rules, stream schema and file list (an index of parquet files).

Object storage (for example, Amazon S3, MinIO, RustFS or GCS) stores all the parquet files data.
