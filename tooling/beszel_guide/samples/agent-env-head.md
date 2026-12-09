## Agent

Environment variables may optionally be prefixed with `BESZEL_AGENT_`.

`Since` shows the first Beszel release where the variable is mentioned in the public release notes.

| Name                      | Default | Description                                                                                          | Since |
| ------------------------- | ------- | ---------------------------------------------------------------------------------------------------- | ----- |
| `ALL_PROXY`               | unset   | SOCKS5 proxy for the agent's outbound WebSocket connection to the hub. | - |
| `CA_CERT_FILE`            | unset   | Set to a PEM certificate file if hub uses private or self-signed CA.                                 | 0.19.0 |
| `CONTAINER_NAME_LABEL`    | unset   | Name containers using a Docker label or label template. See [`CONTAINER_NAME_LABEL`](#container-name-label). | 0.21.1 |
| `DATA_DIR`                | unset   | Persistent data directory.                                                                           | - |
| `DISABLE_SSH`             | false   | Disable the SSH server completely (WebSocket connection only).                                       | 0.18.4 |
| `DISK_USAGE_CACHE`        | unset   | Provide a duration like `5m` or `1h` to cache usage of extra disks and avoid waking them to recheck. | 0.17.0 |
| `DOCKER_HOST`             | unset   | Overrides the Docker host (docker.sock).                                                             | - |
| `DOCKER_IMAGE_CHECK`      | true    | Check container images for available updates. Set to `false` to disable registry requests.           | - |
| `DOCKER_TIMEOUT`          | `2100ms`| Overrides the Docker API call timeout. Accepts Go duration format (e.g. `5s`, `2100ms`).            | - |
| `EXCLUDE_CONTAINERS`      | unset   | Exclude containers from being monitored.                                                             | 0.15.3 |
| `EXCLUDE_SMART`           | unset   | Exclude S.M.A.R.T. devices from being monitored.                                                     | 0.16.0 |
| `EXIT_ON_DNS_ERROR`       | false   | Exit the agent instead of retrying when a DNS lookup failure occurs on the hub connection.           | - |
| `EXTRA_FILESYSTEMS`       | unset   | Monitor extra disks if using binary. See [Additional Disks](./additional-disks).                     | - |
| `FAN_SENSORS`             | unset   | Whitelist or blacklist fan sensors. See [`FAN_SENSORS`](#fan-sensors).                               | 0.21.2 |
