import unittest
from unittest.mock import MagicMock, patch
from app.indexer import ElasticIndexer
from app.metrics import DOC_WRITES

class TestElasticIndexer(unittest.TestCase):

    def setUp(self):
        # Create a mock config object
        self.mock_config = MagicMock()
        self.mock_config.ELASTIC_URL = "http://localhost:9200"
        self.mock_config.ELASTIC_INDEX = "test-index"
        self.mock_config.ELASTIC_USERNAME = ""
        self.mock_config.ELASTIC_PASSWORD = ""

        # Initialize the indexer
        self.indexer = ElasticIndexer(self.mock_config)

    @patch('app.indexer.helpers.bulk')
    def test_bulk_index_success(self, mock_bulk):
        """Test that bulk_index successfully processes documents and updates metrics"""

        # Setup the mock to return (success_count, failures)
        mock_bulk.return_value = (2, [])
        
        sample_docs = [{"data": "test1"}, {"data": "test2"}]
        
        # We need to track the metric value before the call
        # Note: In prometheus_client, we use ._value.get() for testing internal values
        before_value = DOC_WRITES.labels(status="success")._value.get()
        
        self.indexer.bulk_index(sample_docs)

        # Verify helpers.bulk was called once
        self.assertTrue(mock_bulk.called)
        
        # Verify metrics were incremented by 2
        after_value = DOC_WRITES.labels(status="success")._value.get()
        self.assertEqual(after_value, before_value + 2)

    @patch('app.indexer.helpers.bulk')
    def test_bulk_index_exception(self, mock_bulk):
        """Test that indexer handles connection errors gracefully"""
        
        # Setup the mock to raise an exception (like a network timeout)
        mock_bulk.side_effect = Exception("Connection Refused")
        
        sample_docs = [{"data": "fail"}]
        before_fail_value = DOC_WRITES.labels(status="fail")._value.get()

        # The function should catch the exception and log it, not crash
        try:
            self.indexer.bulk_index(sample_docs)
        except Exception as e:
            self.fail(f"bulk_index raised {e} instead of handling it.")

        # Verify fail metric was incremented
        after_fail_value = DOC_WRITES.labels(status="fail")._value.get()
        self.assertEqual(after_fail_value, before_fail_value + 1)

if __name__ == '__main__':
    unittest.main()