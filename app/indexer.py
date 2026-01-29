import time
from elasticsearch import Elasticsearch, helpers
from elastic_transport import ConnectionTimeout, ConnectionError
from app.metrics import DOC_WRITES, BULK_REQUESTS, BULK_LATENCY
import logging

class ElasticIndexer:
    def __init__(self, config):
        self.index_name = config.ELASTIC_INDEX
        self.client = Elasticsearch(
            config.ELASTIC_URL,
            request_timeout=30, 
            retry_on_timeout=True,
            max_retries=3
        )

    def wait_until_ready(self):
        """Block until Elasticsearch is actually reachable."""
        logging.info("Checking Elasticsearch availability...")
        attempts = 0
        while attempts < 30:
            try:
                # ping() returns True if it works, False if 404/etc.
                # It raises ConnectionError if it can't even reach the port.
                if self.client.ping():
                    logging.info("Elasticsearch is UP and joined the cluster.")
                    return True
            except (ConnectionError, ConnectionTimeout):
                # This catches the exact error in your logs
                pass
            
            attempts += 1
            logging.warning(f"Waiting for ES... (Attempt {attempts}/30)")
            time.sleep(5) # Shorter sleep, more frequent checks
        
        raise Exception("Could not connect to Elasticsearch.")

    def refresh_index(self):
        self.client.indices.refresh(index=self.index_name)

    def bulk_index(self, documents):
        if not documents:
            return

        actions = [{"_index": self.index_name, "_source": doc} for doc in documents]

        # Start Timer
        start = time.perf_counter()
        outcome = "success"

        try:
            success, failed = helpers.bulk(
                self.client, 
                actions, 
                raise_on_error=False,
                request_timeout=60, # Give bulk requests more time
            )

            if failed:
                outcome = "partial_fail"
                DOC_WRITES.labels(status="fail").inc(failed)
                logging.error(f"Failed to index {failed} documents")

            DOC_WRITES.labels(status="success").inc(success)
            logging.info(f"Successfully indexed {success} packets.")

        except Exception as e:
            outcome = "fail"
            logging.error(f"Critical Elastic error: {e}")
            DOC_WRITES.labels(status="fail").inc(len(documents))

        finally:
            # Observe the duration
            BULK_REQUESTS.labels(outcome=outcome).inc()
            BULK_LATENCY.labels(outcome=outcome).observe(time.perf_counter() - start)
