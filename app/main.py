import time
import logging
import argparse
from prometheus_client import start_http_server
from app.metrics import PACKET_COUNT, BYTES_COUNT, PACKET_SIZE_HIST, BUFFER_SIZE_GAUGE, PROCESSING_COMPLETE
from app.config import Config
from app.parser import parse_pcap
from app.indexer import ElasticIndexer

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def parse_args():
    parser = argparse.ArgumentParser(description="PCAP Analyzer Service")
    # allow either: python -m app.main ./file.pcap
    parser.add_argument("pcap_file", nargs="?", help="Path to the pcap file (positional)")
    # or: python -m app.main --pcap-file ./file.pcap
    parser.add_argument(
        "-p", "--pcap-file",
        dest="pcap_file_flag",
        help="Path to the pcap file (overrides PCAP_FILE env var)"
    )
    return parser.parse_args()

def main():
    args = parse_args()
    cfg = Config()

    # CLI override (flag wins over positional if both provided)
    pcap_from_cli = args.pcap_file_flag or args.pcap_file
    if pcap_from_cli:
        cfg.PCAP_FILE = pcap_from_cli
    
    # Start Prometheus Server
    logging.info(f"Starting Prometheus metrics on port {cfg.METRICS_PORT}")
    start_http_server(cfg.METRICS_PORT)
    
    # Initialize Elastic Client
    indexer = ElasticIndexer(cfg)
    
    # Don't start parsing until the database is ready
    indexer.wait_until_ready()

    # Process PCAP
    logging.info(f"Reading pcap file: {cfg.PCAP_FILE}")
    
    batch_buffer = []

    # Initialize Gauge
    BUFFER_SIZE_GAUGE.set(0)
    PROCESSING_COMPLETE.set(0)
    
    for packet_doc in parse_pcap(cfg.PCAP_FILE):
        protocol = str(packet_doc.get("l4_protocol") or "unknown")
        pkt_len = int(packet_doc.get("packet_length") or 0)
        
        # Update Counters
        PACKET_COUNT.labels(protocol=protocol).inc()
        BYTES_COUNT.labels(protocol=protocol).inc(pkt_len)

        # Update Histogram
        PACKET_SIZE_HIST.labels(protocol=protocol).observe(pkt_len)
        
        # Add to batch
        batch_buffer.append(packet_doc)

        # Update Gauge
        BUFFER_SIZE_GAUGE.set(len(batch_buffer))
        
        # Flush if batch size reached
        if len(batch_buffer) >= cfg.BATCH_SIZE:
            indexer.bulk_index(batch_buffer)
            batch_buffer = []
            BUFFER_SIZE_GAUGE.set(0) # Reset Gauge after flush

    # Flush remaining packets
    if batch_buffer:
        indexer.bulk_index(batch_buffer)
        BUFFER_SIZE_GAUGE.set(0)

    indexer.refresh_index()
    PROCESSING_COMPLETE.set(1)
    logging.info("Processing complete. Keeping service alive for metrics scraping...")
    
    # Keep script running so Prometheus can be scraped
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()