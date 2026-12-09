## Network requirements

This is a list of ports and remote hosts that Beszel communicates with, based on the default configuration. Using SMTP for email or S3 for backups will require connections to other hosts.

### Agent

#### Incoming

| Port  | Purpose                                                                 |
| ----- | ----------------------------------------------------------------------- |
| 45876 | Allows the hub to connect to the agent via SSH. Port may be customized. |

#### Outgoing

| Remote host    | Port | Purpose                                                                                                                |
| -------------- | ---- | ---------------------------------------------------------------------------------------------------------------------- |
| Your hub URL   | 8090 | Agent initiated WebSocket connection to `/api/beszel/agent-connect`. Port may be customized or accessed through proxy. |
| github.com     | 443  | Check / download updates (not needed if using Docker)                                                                  |
| api.github.com | 443  | Check / download updates (not needed if using Docker)                                                                  |

### Hub

#### Incoming

| Port | Purpose                                                                                                                                                   |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 8090 | HTTP access to the web UI. Port may be customized or accessed through proxy. `/api/beszel/agent-connect` should be accessible to allow agent connections. |

#### Outgoing

| Remote host    | Port  | Purpose                                                |
| -------------- | ----- | ------------------------------------------------------ |
| Your agents    | 45876 | SSH connection to your agents. Port may be customized. |
| github.com     | 443   | Check / download updates (not needed if using Docker)  |
| api.github.com | 443   | Check / download updates (not needed if using Docker)  |
