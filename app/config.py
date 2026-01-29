import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    PCAP_FILE = os.getenv("PCAP_FILE", "/app/sample.pcap")
    
    # Elasticsearch
    ELASTIC_URL = os.getenv("ELASTIC_URL", "http://localhost:9200")
    ELASTIC_INDEX = os.getenv("ELASTIC_INDEX", "pcap-packets")
    ELASTIC_USERNAME = os.getenv("ELASTIC_USERNAME", "")
    ELASTIC_PASSWORD = os.getenv("ELASTIC_PASSWORD", "")
    
    # Prometheus
    METRICS_PORT = int(os.getenv("METRICS_PORT", 9100))
    
    # Batching for Elastic writes
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 500))