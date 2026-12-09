## Curl Log Ingestion - HTTP API Testing

### Single record

```shell
curl http://localhost:5080/api/default/quickstart1/_json -i -u 'root@example.com:<YOUR_PASSWORD>' -d '[{"level":"info","job":"test","log":"test message for openobserve"}]'
```
