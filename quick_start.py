"""
QUICK START GUIDE & EXAMPLE USAGE
Run this script to see the system in action
$ python quick_start.py
"""

import json
import sys
from datetime import datetime
from smart_price_tracker_project import (
    PriceTrackerEngine, 
    PriceAnalyzer,
    DatabaseManager
)

def print_header(title):
    """Print formatted header"""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def example_1_basic_tracking():
    """Example 1: Basic Product Tracking"""
    print_header("EXAMPLE 1: BASIC PRODUCT TRACKING")
    
    engine = PriceTrackerEngine()
    
    # Add some sample products
    products = [
        {
            "name": "MacBook Pro 14-inch",
            "url": "https://www.amazon.in/Apple-MacBook-Pro-14-inch/dp/XXXX",
            "source": "Amazon",
            "category": "Electronics"
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "url": "https://www.flipkart.com/samsung-galaxy-s24-ultra/",
            "source": "Flipkart",
            "category": "Mobile"
        },
        {
            "name": "iPad Air",
            "url": "https://www.amazon.in/Apple-iPad-Air-Latest/dp/XXXX",
            "source": "Amazon",
            "category": "Tablets"
        }
    ]
    
    print("Adding products to track...\n")
    for product in products:
        result = engine.track_product(**product)
        if result:
            print(f"✓ Added: {product['name']}")
    
    print("\nProducts added successfully!")
    return engine

def example_2_add_price_history(engine):
    """Example 2: Add Price History Data"""
    print_header("EXAMPLE 2: ADDING SYNTHETIC PRICE HISTORY")
    
    # Get product IDs
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM products LIMIT 3')
        products = cursor.fetchall()
    
    # Add synthetic price history for demonstration
    price_data = {
        1: [45000, 45500, 45200, 44800, 44500, 43900, 43500, 44000, 44200, 45100],
        2: [79999, 80500, 80200, 79500, 78999, 78500, 77999, 78200, 79100, 79999],
        3: [54999, 55200, 55000, 54500, 54000, 53500, 53000, 53200, 54100, 54999],
    }
    
    print("Adding price history for each product...\n")
    for product_id, prices in price_data.items():
        for price in prices:
            engine.db.add_price_record(product_id, float(price))
        print(f"✓ Added {len(prices)} price points for product {product_id}")

def example_3_price_analysis(engine):
    """Example 3: Price Analysis & Statistics"""
    print_header("EXAMPLE 3: PRICE ANALYSIS & STATISTICS")
    
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM products LIMIT 3')
        products = cursor.fetchall()
    
    analyzer = PriceAnalyzer()
    
    print("Analyzing prices for each product:\n")
    for product_id, product_name in products:
        price_history = engine.db.get_price_history(product_id)
        stats = analyzer.get_price_statistics(price_history)
        
        print(f"\n📊 {product_name}")
        print(f"   Current Price: ₹{stats['current']:,.2f}")
        print(f"   Minimum Price: ₹{stats['min']:,.2f}")
        print(f"   Maximum Price: ₹{stats['max']:,.2f}")
        print(f"   Average Price: ₹{stats['avg']:,.2f}")
        print(f"   Std Deviation: ₹{stats['std']:,.2f}")
        print(f"   Price Trend: {stats['trend'].upper()}")
        print(f"   Overall Change: {stats['change_percent']:+.2f}%")

def example_4_predictions(engine):
    """Example 4: ML-Based Price Predictions"""
    print_header("EXAMPLE 4: ML-BASED PRICE PREDICTIONS")
    
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM products LIMIT 3')
        products = cursor.fetchall()
    
    analyzer = PriceAnalyzer()
    
    print("ML predictions for the next 7 days:\n")
    for product_id, product_name in products:
        price_history = engine.db.get_price_history(product_id)
        is_good_time, reason, predicted = analyzer.predict_optimal_buy_time(
            price_history
        )
        
        current = price_history[-1]['price']
        predicted_change = ((predicted - current) / current * 100)
        
        print(f"\n🤖 {product_name}")
        print(f"   Current Price: ₹{current:,.2f}")
        print(f"   Predicted (7d): ₹{predicted:,.2f}")
        print(f"   Expected Change: {predicted_change:+.2f}%")
        print(f"   Buy Now? {'YES ✓' if is_good_time else 'WAIT ✗'}")
        print(f"   Reason: {reason}")

def example_5_anomaly_detection(engine):
    """Example 5: Anomaly Detection"""
    print_header("EXAMPLE 5: ANOMALY DETECTION")
    
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id, name FROM products LIMIT 3')
        products = cursor.fetchall()
    
    analyzer = PriceAnalyzer()
    
    print("Checking for price anomalies:\n")
    for product_id, product_name in products:
        price_history = engine.db.get_price_history(product_id)
        anomaly_detected, message = analyzer.detect_anomaly(price_history)
        
        status = "🚨 ANOMALY" if anomaly_detected else "✓ NORMAL"
        print(f"{status}: {product_name}")
        print(f"   {message}\n")

def example_6_report_generation(engine):
    """Example 6: Comprehensive Report Generation"""
    print_header("EXAMPLE 6: COMPREHENSIVE REPORT GENERATION")
    
    report = engine.generate_report()
    
    print(f"Report Generated: {report['generated_at']}\n")
    print(f"Total Products: {len(report['products'])}\n")
    
    for product in report['products']:
        print(f"\n📈 {product['name']}")
        print(f"   ID: {product['id']}")
        
        stats = product['statistics']
        print(f"   Price Stats: ₹{stats['current']:,.0f} (min: {stats['min']:,.0f}, max: {stats['max']:,.0f})")
        
        rec = product['recommendation']
        buy_status = "BUY NOW" if rec['buy_now'] else "WAIT"
        print(f"   Recommendation: [{buy_status}] {rec['reason']}")
        print(f"   Predicted: ₹{rec['predicted_price']:,.2f}")
        
        recent = product['recent_prices']
        print("   Last 3 prices:", ["₹{:,.0f}".format(p["price"]) for p in recent[-3:]])

def example_7_alerts(engine):
    """Example 7: Alert Management"""
    print_header("EXAMPLE 7: ALERT MANAGEMENT")
    
    # Simulate some alerts
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM products LIMIT 1')
        product_id = cursor.fetchone()[0]
    
    engine.db.add_alert(product_id, 'price_drop', 45000, 43500)
    
    alerts = engine.db.get_unnotified_alerts()
    
    print(f"Pending Alerts: {len(alerts)}\n")
    for alert in alerts:
        change = alert['percentage_change']
        print(f"🔔 {alert['name']}")
        print(f"   Type: {alert['alert_type']}")
        print(f"   Price Change: ₹{alert['old_price']} → ₹{alert['new_price']}")
        print(f"   Change: {change:+.2f}%")
        print(f"   Product URL: {alert['url']}\n")

def example_8_database_inspection(engine):
    """Example 8: Database Inspection"""
    print_header("EXAMPLE 8: DATABASE INSPECTION")
    
    import sqlite3
    with sqlite3.connect(engine.db.db_path) as conn:
        cursor = conn.cursor()
        
        # Count products
        cursor.execute('SELECT COUNT(*) FROM products')
        product_count = cursor.fetchone()[0]
        
        # Count price records
        cursor.execute('SELECT COUNT(*) FROM price_history')
        price_count = cursor.fetchone()[0]
        
        # Count alerts
        cursor.execute('SELECT COUNT(*) FROM price_alerts')
        alert_count = cursor.fetchone()[0]
        
        # Latest scrape time
        cursor.execute('SELECT MAX(scraped_at) FROM price_history')
        latest_scrape = cursor.fetchone()[0]
    
    print(f"📊 Database Statistics\n")
    print(f"   Total Products: {product_count}")
    print(f"   Total Price Records: {price_count}")
    print(f"   Total Alerts: {alert_count}")
    print(f"   Avg Records per Product: {price_count/product_count if product_count > 0 else 0:.1f}")
    print(f"   Latest Scrape: {latest_scrape or 'None'}")

def example_9_configuration():
    """Example 9: Configuration Overview"""
    print_header("EXAMPLE 9: CONFIGURATION OVERVIEW")
    
    from smart_price_tracker_project import config
    
    print(f"Current Configuration:\n")
    print(f"   Database Path: {config.DB_PATH}")
    print(f"   Max Workers: {config.MAX_WORKERS}")
    print(f"   Request Timeout: {config.REQUEST_TIMEOUT}s")
    print(f"   Retry Attempts: {config.RETRY_ATTEMPTS}")
    print(f"   Headless Mode: {config.HEADLESS}")
    print(f"   Price Drop Threshold: {config.PRICE_DROP_THRESHOLD}%")
    print(f"   Min Data Points: {config.MIN_DATA_POINTS}")
    print(f"   Email Notifications: {'Enabled' if config.EMAIL_ENABLED else 'Disabled'}")

def main():
    """Run all examples"""
    try:
        print("\n" + "="*70)
        print(" SMART E-COMMERCE PRICE TRACKER - QUICK START GUIDE")
        print("="*70)
        
        # Example 1: Basic Tracking
        engine = example_1_basic_tracking()
        
        # Example 2: Add Price History
        example_2_add_price_history(engine)
        
        # Example 3: Analysis
        example_3_price_analysis(engine)
        
        # Example 4: Predictions
        example_4_predictions(engine)
        
        # Example 5: Anomaly Detection
        example_5_anomaly_detection(engine)
        
        # Example 6: Report Generation
        example_6_report_generation(engine)
        
        # Example 7: Alerts
        example_7_alerts(engine)
        
        # Example 8: Database Inspection
        example_8_database_inspection(engine)
        
        # Example 9: Configuration
        example_9_configuration()
        
        # Final message
        print_header("QUICK START COMPLETE ✓")
        print("""
Next Steps:

1. Review the main files:
   - smart_price_tracker_project.py  (Core logic)
   - api_server.py                    (REST API)
   - test_price_tracker.py           (Unit tests)

2. Run the API server:
   $ python api_server.py
   Then visit: http://localhost:5000/api/v1/health

3. Execute the test suite:
   $ pytest test_price_tracker.py -v --cov

4. Customize for your needs:
   - Edit .env file for configuration
   - Add more e-commerce platforms
   - Implement additional ML models
   - Deploy to production

5. View documentation:
   - README.md for full project overview
   - Code docstrings for implementation details
   - API documentation in api_server.py

Happy tracking! 🚀
        """)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
