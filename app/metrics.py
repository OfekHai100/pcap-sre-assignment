from prometheus_client import Counter, Histogram, Gauge

# Minimum Metrics Required
PACKET_COUNT = Counter(
    'pcap_packets_total', 
    'Total packets processed', 
    ['protocol']
)

BYTES_COUNT = Counter(
    'pcap_bytes_total', 
    'Total bytes processed', 
    ['protocol']
)

DOC_WRITES = Counter(
    'pcap_elastic_write_total',
    'Document writes attempted to Elasticsearch',
    ['status']  # success | fail
)

# Histogram for Packet Size distribution (Buckets: 64B, 128B, 1024B, 1518B, 9000B)
PACKET_SIZE_HIST = Histogram(
    'pcap_packet_size_bytes', 
    'Distribution of packet sizes', 
    ['protocol'],
    buckets=[64, 128, 256, 512, 1024, 1518, 9000]
)

# Gauge to track internal buffer pressure
BUFFER_SIZE_GAUGE = Gauge('pcap_buffer_size', 'Current number of packets in the batch buffer')

# 0 while the service is still parsing/indexing the PCAP, flips to 1 once all packets were processed and final flush finished.
PROCESSING_COMPLETE = Gauge(
    'pcap_processing_complete',
    'Indicates if pcap processing is complete (1 = complete, 0 = in progress)'
)
# Track how long writes take (Buckets tailored for DB writes: 10ms to 10s)
BULK_LATENCY = Histogram(
    'pcap_elastic_bulk_write_seconds',
    'Time spent writing a bulk batch to Elasticsearch',
    ['outcome'],  # success | partial_fail | fail
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

# One increment per bulk call. outcome=success (all docs ok) | partial_fail (some failed) | fail (bulk raised / all failed)
BULK_REQUESTS = Counter(
    'pcap_elastic_bulk_requests_total',
    'Bulk write requests to Elasticsearch',
    ['outcome']  # success | partial_fail | fail
)