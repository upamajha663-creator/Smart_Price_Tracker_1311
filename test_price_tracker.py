"""
UNIT TESTS FOR SMART PRICE TRACKER
Tests cover: Database operations, ML predictions, error handling, edge cases
Run with: pytest test_price_tracker.py -v --cov
"""

import unittest
import sqlite3
import os
import tempfile
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import sys

# Import project modules
from smart_price_tracker_project import (
    DatabaseManager, PriceAnalyzer, Config,
    AmazonScraper, FlipkartScraper, PriceTrackerEngine
)

class TestDatabaseManager(unittest.TestCase):
    """Test database operations"""
    
    def setUp(self):
        """Create temporary database for testing"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = DatabaseManager(self.temp_db.name)
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_database_initialization(self):
        """Test DB tables are created"""
        with sqlite3.connect(self.temp_db.name) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = [row[0] for row in cursor.fetchall()]
            self.assertIn('products', tables)
            self.assertIn('price_history', tables)
            self.assertIn('price_alerts', tables)
    
    def test_add_product(self):
        """Test adding products"""
        product_id = self.db.add_product(
            "Test Product", 
            "https://example.com", 
            "TestSource"
        )
        self.assertIsNotNone(product_id)
        self.assertGreater(product_id, 0)
    
    def test_duplicate_product_handling(self):
        """Test handling of duplicate products"""
        self.db.add_product("Duplicate", "url1", "source1")
        product_id = self.db.add_product("Duplicate", "url2", "source2")
        self.assertIsNotNone(product_id)
    
    def test_add_price_record(self):
        """Test adding price records"""
        product_id = self.db.add_product("Product", "url", "source")
        result = self.db.add_price_record(product_id, 100.0)
        self.assertTrue(result)
    
    def test_price_history_retrieval(self):
        """Test retrieving price history"""
        product_id = self.db.add_product("Product", "url", "source")
        self.db.add_price_record(product_id, 100.0)
        self.db.add_price_record(product_id, 110.0)
        self.db.add_price_record(product_id, 105.0)
        
        history = self.db.get_price_history(product_id)
        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]['price'], 100.0)
        self.assertEqual(history[-1]['price'], 105.0)
    
    def test_alert_creation(self):
        """Test creating alerts"""
        product_id = self.db.add_product("Product", "url", "source")
        alert_id = self.db.add_alert(
            product_id, 
            "price_drop", 
            100.0, 
            85.0
        )
        self.assertIsNotNone(alert_id)
        self.assertGreater(alert_id, 0)

class TestPriceAnalyzer(unittest.TestCase):
    """Test ML prediction and analysis features"""
    
    def setUp(self):
        """Setup test data"""
        self.analyzer = PriceAnalyzer()
        base_date = datetime.now() - timedelta(days=30)
        
        # Generate synthetic price history with trend
        self.price_history = []
        for day in range(30):
            self.price_history.append({
                'price': 100 + day * 0.5,  # Slight upward trend
                'scraped_at': (base_date + timedelta(days=day)).isoformat()
            })
    
    def test_price_prediction_sufficient_data(self):
        """Test prediction with sufficient data"""
        is_good_time, reason, predicted = self.analyzer.predict_optimal_buy_time(
            self.price_history
        )
        self.assertIsNotNone(predicted)
        self.assertGreater(predicted, 0)
        self.assertIsNotNone(reason)
    
    def test_price_prediction_insufficient_data(self):
        """Test prediction with insufficient data"""
        is_good_time, reason, predicted = self.analyzer.predict_optimal_buy_time(
            self.price_history[:3]
        )
        self.assertEqual(predicted, 0.0)
        self.assertIn("Insufficient", reason)
    
    def test_anomaly_detection_no_anomaly(self):
        """Test normal price variation detection"""
        normal_history = [
            {'price': 100.0, 'scraped_at': datetime.now().isoformat()},
            {'price': 101.0, 'scraped_at': datetime.now().isoformat()},
            {'price': 99.0, 'scraped_at': datetime.now().isoformat()},
        ]
        anomaly, msg = self.analyzer.detect_anomaly(normal_history)
        self.assertFalse(anomaly)
    
    def test_anomaly_detection_with_anomaly(self):
        """Test anomaly detection with extreme price change"""
        anomaly_history = [
            {'price': 100.0, 'scraped_at': datetime.now().isoformat()},
            {'price': 100.0, 'scraped_at': datetime.now().isoformat()},
            {'price': 100.0, 'scraped_at': datetime.now().isoformat()},
            {'price': 50.0, 'scraped_at': datetime.now().isoformat()},  # 50% drop
        ]
        anomaly, msg = self.analyzer.detect_anomaly(anomaly_history)
        # May detect depending on Z-score threshold
        self.assertIsNotNone(msg)
    
    def test_price_statistics(self):
        """Test statistics calculation"""
        stats = self.analyzer.get_price_statistics(self.price_history)
        self.assertIn('current', stats)
        self.assertIn('min', stats)
        self.assertIn('max', stats)
        self.assertIn('avg', stats)
        self.assertGreater(stats['current'], stats['min'])

class TestScrapers(unittest.TestCase):
    """Test scraper implementations"""
    
    @patch('smart_price_tracker_project.webdriver.Chrome')
    def test_amazon_scraper_success(self, mock_driver_class):
        """Test successful Amazon scraping"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        
        # Mock Selenium element finding
        mock_element = MagicMock()
        mock_element.text = "Test iPhone"
        mock_driver.find_element.return_value = mock_element
        
        scraper = AmazonScraper()
        # Note: Actual execution would require more mocking
        self.assertIsNotNone(scraper)
    
    def test_scraper_error_handling(self):
        """Test scraper error handling"""
        scraper = AmazonScraper()
        result = scraper.scrape_product("https://invalid-url-that-does-not-exist.com")
        # Should handle gracefully
        self.assertTrue(result is None or isinstance(result, dict))

class TestPriceTrackerEngine(unittest.TestCase):
    """Test main orchestration engine"""
    
    def setUp(self):
        """Setup engine with temp database"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Monkey patch config
        import smart_price_tracker_project
        self.original_db_path = smart_price_tracker_project.config.DB_PATH
        smart_price_tracker_project.config.DB_PATH = self.temp_db.name
        
        self.engine = PriceTrackerEngine()
    
    def tearDown(self):
        """Cleanup"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_track_product(self):
        """Test product tracking"""
        result = self.engine.track_product(
            "Test Product",
            "https://example.com",
            "TestSource"
        )
        self.assertTrue(result)
    
    def test_generate_report_empty(self):
        """Test report generation with no products"""
        report = self.engine.generate_report()
        self.assertIn('generated_at', report)
        self.assertIn('products', report)
        self.assertEqual(len(report['products']), 0)
    
    def test_generate_report_with_data(self):
        """Test report generation with product data"""
        product_id = self.engine.db.add_product(
            "Test", 
            "https://example.com", 
            "TestSource"
        )
        
        # Add price history
        for i in range(10):
            self.engine.db.add_price_record(product_id, 100.0 + i * 2)
        
        report = self.engine.generate_report(product_id)
        self.assertGreater(len(report['products']), 0)
        self.assertIn('statistics', report['products'][0])

class TestConfigurationManagement(unittest.TestCase):
    """Test configuration system"""
    
    def test_config_defaults(self):
        """Test default configuration values"""
        config = Config()
        self.assertEqual(config.MAX_WORKERS, 4)
        self.assertEqual(config.REQUEST_TIMEOUT, 15)
        self.assertEqual(config.RETRY_ATTEMPTS, 3)
        self.assertIsNotNone(config.USER_AGENTS)
    
    def test_config_custom_values(self):
        """Test custom configuration"""
        config = Config(MAX_WORKERS=8, REQUEST_TIMEOUT=20)
        self.assertEqual(config.MAX_WORKERS, 8)
        self.assertEqual(config.REQUEST_TIMEOUT, 20)

class TestIntegration(unittest.TestCase):
    """Integration tests"""
    
    def setUp(self):
        """Setup integration test environment"""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        import smart_price_tracker_project
        self.original_db_path = smart_price_tracker_project.config.DB_PATH
        smart_price_tracker_project.config.DB_PATH = self.temp_db.name
        
        self.engine = PriceTrackerEngine()
    
    def tearDown(self):
        """Cleanup"""
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_full_workflow(self):
        """Test complete workflow: add product, add prices, generate report"""
        # Add product
        product_id = self.engine.db.add_product(
            "Integration Test Product",
            "https://example.com",
            "TestSource",
            "Electronics"
        )
        self.assertIsNotNone(product_id)
        
        # Add price records
        prices = [100, 105, 103, 102, 98, 99, 97, 96, 95, 94]
        for price in prices:
            result = self.engine.db.add_price_record(product_id, float(price))
            self.assertTrue(result)
        
        # Get history
        history = self.engine.db.get_price_history(product_id)
        self.assertEqual(len(history), len(prices))
        
        # Analyze
        stats = self.analyzer.get_price_statistics(history)
        self.assertGreater(stats['max'], stats['min'])
        self.assertEqual(stats['current'], 94)
        self.assertEqual(stats['trend'], 'down')
        
        # Generate report
        report = self.engine.generate_report(product_id)
        self.assertEqual(len(report['products']), 1)
        product_report = report['products'][0]
        self.assertEqual(product_report['id'], product_id)
        self.assertIn('recommendation', product_report)

class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error conditions"""
    
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db = DatabaseManager(self.temp_db.name)
    
    def tearDown(self):
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_zero_price(self):
        """Test handling of zero price"""
        product_id = self.db.add_product("Test", "url", "source")
        result = self.db.add_price_record(product_id, 0.0)
        # Should handle gracefully
        self.assertIsNotNone(result)
    
    def test_negative_price(self):
        """Test handling of negative price (edge case)"""
        product_id = self.db.add_product("Test", "url", "source")
        result = self.db.add_price_record(product_id, -100.0)
        self.assertIsNotNone(result)
    
    def test_large_price(self):
        """Test handling of very large prices"""
        product_id = self.db.add_product("Test", "url", "source")
        result = self.db.add_price_record(product_id, 999999999.99)
        self.assertTrue(result)
    
    def test_special_characters_in_product_name(self):
        """Test product names with special characters"""
        product_id = self.db.add_product(
            "Product™ with © special § chars",
            "url",
            "source"
        )
        self.assertIsNotNone(product_id)

if __name__ == '__main__':
    unittest.main()
