
# PCAP Analyzer Service

A robust, containerized Python microservice designed to parse network packet capture (PCAP) files, extract Layer 4 metadata, and ingest the data into **Elasticsearch** for analysis. The service includes built-in **Prometheus** metrics for observability.

## Quick Start

The system is designed to run with minimal friction using Docker Compose.

### Prerequisites
* Docker & Docker Compose
* A `.pcap` file (`sample.pcap` in the root directory for default use)
* Python 3.9+ for unit tests only

### How to Run
1. **Place your capture file** in the project root:
   ```bash
   cp /path/to/your/capture.pcap ./sample.pcap
    ```

2. **Launch the stack** (Elasticsearch, Kibana - only optional, and the Analyzer):
    ```bash
    docker compose up --build
    ```
    or (on Compose v1)
    ```bash
    docker-compose up --build
    ```

3. **Wait for initialization**. The Python service will automatically wait for Elasticsearch to become healthy before starting the ingestion process.

## Troubleshooting: Elasticsearch URL inside Docker (timeouts / connection errors)
By default, the analyzer connects to Elasticsearch using:

* `ELASTIC_URL=http://host.docker.internal:9200`

This works well on **Docker Desktop** (Windows/macOS), and on many Linux setups when `extra_hosts: host.docker.internal:host-gateway` is present.

If anything breaks (timeouts / connection errors), switch to the Docker-internal service name instead (this is usually the most correct option inside Compose networks):

* Under:
    ```bash
    pcap-analyzer:
        enviroment:
    ```
    (And also kibana if used)
* Change:

  * `ELASTIC_URL=http://host.docker.internal:9200`
* To:

  * `ELASTIC_URL=http://elasticsearch:9200`

**Why:** In Docker Compose, containers can reach each other by service name on the internal Docker network, so http://elasticsearch:9200 is the most portable and reliable way for the analyzer container to talk to the Elasticsearch container. http://host.docker.internal:9200 routes traffic out to the host and back in via the published port, which can be OS/Docker-setup dependent (especially on Linux) and is more likely to break on someone else’s machine.

## Configuration

The application is configured via Environment Variables. You can modify these in `docker-compose.yml` or a `.env` file.

| Variable | Default | Description |
| --- | --- | --- |
| `ELASTIC_URL` | `http://host.docker.internal:9200` | Address of the Elasticsearch instance. (change to http://elasticsearch:9200 if doesn't work) |
| `ELASTIC_INDEX` | `pcap-packets` | The index name to write documents to. |
| `PCAP_FILE` | `/app/sample.pcap` | Path to the pcap file inside the container. |
| `BATCH_SIZE` | `500` | Number of documents to buffer before a bulk write. (500 is usually a default to optimize for I/O throughput while maintaining a small memory footprint) |
| `LOG_LEVEL` | `INFO` | Logging verbosity (DEBUG, INFO, ERROR). |

---

## Data Schema

Each packet is transformed into a structured JSON document before being indexed.

### Example Document

```json
{
  "timestamp": 1678886.12,
  "packet_length": 64,
  "l4_protocol": "tcp",
  "src_ip": "192.168.1.5",
  "dst_ip": "142.250.1.1",
  "src_port": 54322,
  "dst_port": 443
}

```

* **Note:** Non-IP traffic (ARP, etc.) will have `src_ip` and `dst_ip` set to `null` and protocol set to `other`.

## Observability & Testing

### 1. Prometheus Metrics

The service exposes a `/metrics` endpoint on port **9100**.

**How to verify:**

```bash
curl http://localhost:9100/metrics

```

**Key Metrics (Prometheus):**

Minimum Required:
* `pcap_packets_total{protocol="tcp|udp|icmp|other"}` — Counter of processed packets (labeled by L4 protocol).
* `pcap_bytes_total{protocol="tcp|udp|icmp|other"}` — Counter of total bytes processed (labeled by L4 protocol).
* `pcap_elastic_write_total{status="success"}` — Number of documents successfully written to Elasticsearch.
* `pcap_elastic_write_total{status="fail"}` — Number of documents that failed to write to Elasticsearch.

Additional Metrics:
* `pcap_packet_size_bytes_bucket / _sum / _count{protocol="..."}` — Packet size histogram.
* `pcap_buffer_size` — Current batch buffer size (gauge).
* `pcap_processing_complete` — 0 while processing, 1 after final flush is done.
* `pcap_elastic_bulk_write_seconds_bucket / _sum / _count{outcome="success|partial_fail|fail"}` — Bulk write latency histogram.
* `pcap_elastic_bulk_requests_total{outcome="success|partial_fail|fail"}` — Bulk request counter.



### 2. Verify Data in Elasticsearch

Check if the index exists and has documents:

```bash
curl "http://localhost:9200/_cat/indices?v"

```

Search for the first 5 documents:

```bash
curl "http://localhost:9200/pcap-packets/_search?size=5&pretty"

```

### 3. Running Unit Tests

To run the test suite (which mocks Elasticsearch and tests parsing logic):

```bash
# Install dependencies locally if needed
pip install -r requirements.txt

# Run tests
python3 -m unittest discover tests

```
