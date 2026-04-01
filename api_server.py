"""
REST API ENDPOINTS FOR SMART PRICE TRACKER
Flask-based REST API for integration with external systems
Run with: python api_server.py
"""

from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import logging
from functools import wraps
from smart_price_tracker_project import (
    PriceTrackerEngine, DatabaseManager, PriceAnalyzer
)

app = Flask(__name__)
logger = logging.getLogger(__name__)

# Initialize engine
engine = PriceTrackerEngine()
analyzer = PriceAnalyzer()

# ============================================================================
# MIDDLEWARE & UTILITIES
# ============================================================================

def require_api_key(f):
    """Decorator for API key validation"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if not api_key or not validate_api_key(api_key):
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated_function

def validate_api_key(key: str) -> bool:
    """Validate API key"""
    # In production, use environment variables or secure key management
    valid_keys = ['demo-key-12345', 'production-key-xyz']
    return key in valid_keys

def json_response(data, status=200):
    """Wrapper for JSON responses"""
    response = {
        'success': status < 400,
        'timestamp': datetime.now().isoformat(),
        'data': data
    }
    return jsonify(response), status

# ============================================================================
# PRODUCT ENDPOINTS
# ============================================================================

@app.route('/api/v1/products', methods=['POST'])
@require_api_key
def create_product():
    """
    Create a new tracked product
    
    Request body:
    {
        "name": "iPhone 15",
        "url": "https://amazon.in/...",
        "source": "Amazon",
        "category": "Electronics"
    }
    """
    try:
        data = request.json
        required_fields = ['name', 'url', 'source']
        
        if not all(field in data for field in required_fields):
            return json_response(
                {'error': f'Missing required fields: {required_fields}'}, 
                400
            )
        
        product_id = engine.db.add_product(
            name=data['name'],
            url=data['url'],
            source=data['source'],
            category=data.get('category', 'Uncategorized')
        )
        
        return json_response({
            'product_id': product_id,
            'message': f"Product '{data['name']}' added successfully"
        }, 201)
    
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        return json_response({'error': str(e)}, 500)

@app.route('/api/v1/products', methods=['GET'])
@require_api_key
def get_products():
    """Get all tracked products"""
    try:
        import sqlite3
        with sqlite3.connect(engine.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT id, name, url, source, category, created_at FROM products'
            )
            columns = [d[0] for d in cursor.description]
            products = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        return json_response({'products': products, 'count': len(products)})
    
    except Exception as e:
        logger.error(f"Error fetching products: {e}")
        return json_response({'error': str(e)}, 500)

@app.route('/api/v1/products/<int:product_id>', methods=['GET'])
@require_api_key
def get_product(product_id):
    """Get detailed product information"""
    try:
        import sqlite3
        with sqlite3.connect(engine.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT id, name, url, source, category, created_at FROM products WHERE id = ?',
                (product_id,)
            )
            row = cursor.fetchone()
            
            if not row:
                return json_response({'error': 'Product not found'}, 404)
            
            columns = [d[0] for d in cursor.description]
            product = dict(zip(columns, row))
        
        # Get price history
        price_history = engine.db.get_price_history(product_id, days=90)
        stats = analyzer.get_price_statistics(price_history)
        
        product['price_statistics'] = stats
        product['price_history_count'] = len(price_history)
        
        return json_response({'product': product})
    
    except Exception as e:
        logger.error(f"Error fetching product {product_id}: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# PRICE TRACKING ENDPOINTS
# ============================================================================

@app.route('/api/v1/products/<int:product_id>/prices', methods=['GET'])
@require_api_key
def get_price_history(product_id):
    """Get price history for a product"""
    try:
        days = request.args.get('days', 30, type=int)
        price_history = engine.db.get_price_history(product_id, days=days)
        
        if not price_history:
            return json_response({'error': 'No price history found'}, 404)
        
        stats = analyzer.get_price_statistics(price_history)
        
        return json_response({
            'product_id': product_id,
            'period_days': days,
            'statistics': stats,
            'history_count': len(price_history),
            'recent_prices': price_history[-10:]  # Last 10 records
        })
    
    except Exception as e:
        logger.error(f"Error fetching price history: {e}")
        return json_response({'error': str(e)}, 500)

@app.route('/api/v1/products/<int:product_id>/prices', methods=['POST'])
@require_api_key
def record_price(product_id):
    """Manually record a price for a product"""
    try:
        data = request.json
        if 'price' not in data:
            return json_response({'error': 'Price field required'}, 400)
        
        result = engine.db.add_price_record(
            product_id,
            float(data['price']),
            availability=data.get('availability', 'in_stock')
        )
        
        if result:
            return json_response({
                'message': 'Price recorded successfully',
                'product_id': product_id,
                'price': data['price']
            }, 201)
        else:
            return json_response({
                'message': 'Duplicate price record (likely already recorded today)'
            }, 200)
    
    except Exception as e:
        logger.error(f"Error recording price: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# ANALYSIS & PREDICTION ENDPOINTS
# ============================================================================

@app.route('/api/v1/products/<int:product_id>/prediction', methods=['GET'])
@require_api_key
def get_prediction(product_id):
    """Get ML-based price prediction"""
    try:
        price_history = engine.db.get_price_history(product_id)
        
        if not price_history:
            return json_response({'error': 'No price history available'}, 404)
        
        is_good_time, reason, predicted_price = analyzer.predict_optimal_buy_time(
            price_history
        )
        
        return json_response({
            'product_id': product_id,
            'current_price': price_history[-1]['price'],
            'predicted_price_7days': predicted_price,
            'recommendation': {
                'should_buy_now': is_good_time,
                'reason': reason
            },
            'data_points': len(price_history)
        })
    
    except Exception as e:
        logger.error(f"Error generating prediction: {e}")
        return json_response({'error': str(e)}, 500)

@app.route('/api/v1/products/<int:product_id>/anomaly', methods=['GET'])
@require_api_key
def detect_anomaly(product_id):
    """Detect price anomalies"""
    try:
        price_history = engine.db.get_price_history(product_id, days=30)
        
        if not price_history:
            return json_response({'error': 'Insufficient data'}, 404)
        
        anomaly_detected, message = analyzer.detect_anomaly(price_history)
        
        return json_response({
            'product_id': product_id,
            'anomaly_detected': anomaly_detected,
            'message': message,
            'data_points': len(price_history)
        })
    
    except Exception as e:
        logger.error(f"Error detecting anomaly: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# ALERT ENDPOINTS
# ============================================================================

@app.route('/api/v1/alerts', methods=['GET'])
@require_api_key
def get_alerts():
    """Get all pending alerts"""
    try:
        alerts = engine.db.get_unnotified_alerts()
        
        return json_response({
            'alerts': alerts,
            'count': len(alerts)
        })
    
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        return json_response({'error': str(e)}, 500)

@app.route('/api/v1/alerts/<int:alert_id>/mark-read', methods=['POST'])
@require_api_key
def mark_alert_read(alert_id):
    """Mark an alert as notified"""
    try:
        import sqlite3
        with sqlite3.connect(engine.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE price_alerts SET notified = 1 WHERE id = ?',
                (alert_id,)
            )
            conn.commit()
        
        return json_response({'message': 'Alert marked as read'})
    
    except Exception as e:
        logger.error(f"Error marking alert: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# SCRAPING ENDPOINTS
# ============================================================================

@app.route('/api/v1/scrape', methods=['POST'])
@require_api_key
def trigger_scraping():
    """Trigger scraping of all products"""
    try:
        # Run scraping in background for production use
        results = engine.scrape_all_products(headless=True)
        
        return json_response({
            'message': 'Scraping completed',
            'results': results
        })
    
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# REPORTING ENDPOINTS
# ============================================================================

@app.route('/api/v1/report', methods=['GET'])
@require_api_key
def get_report():
    """Get comprehensive price analysis report"""
    try:
        product_id = request.args.get('product_id', None, type=int)
        report = engine.generate_report(product_id)
        
        return json_response({
            'report': report,
            'products_count': len(report['products'])
        })
    
    except Exception as e:
        logger.error(f"Error generating report: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# HEALTH & MONITORING
# ============================================================================

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """Health check endpoint (no auth required)"""
    try:
        import sqlite3
        # Test database connection
        with sqlite3.connect(engine.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM products')
            product_count = cursor.fetchone()[0]
        
        return json_response({
            'status': 'healthy',
            'service': 'Smart Price Tracker API',
            'version': '1.0.0',
            'products_tracked': product_count
        })
    
    except Exception as e:
        return json_response({
            'status': 'unhealthy',
            'error': str(e)
        }, 500)

@app.route('/api/v1/metrics', methods=['GET'])
@require_api_key
def get_metrics():
    """Get system metrics"""
    try:
        import sqlite3
        with sqlite3.connect(engine.db.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM products')
            product_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM price_history')
            price_records = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM price_alerts WHERE notified = 0')
            pending_alerts = cursor.fetchone()[0]
        
        return json_response({
            'metrics': {
                'products_tracked': product_count,
                'price_records': price_records,
                'pending_alerts': pending_alerts,
                'avg_prices_per_product': price_records / product_count if product_count > 0 else 0
            }
        })
    
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        return json_response({'error': str(e)}, 500)

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return json_response({'error': 'Endpoint not found'}, 404)

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal server error: {error}")
    return json_response({'error': 'Internal server error'}, 500)

@app.before_request
def log_request():
    """Log incoming requests"""
    logger.info(f"{request.method} {request.path}")

@app.after_request
def log_response(response):
    """Log outgoing responses"""
    logger.info(f"Response: {response.status_code}")
    return response

# ============================================================================
# INITIALIZATION
# ============================================================================

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("""
    ====================================================================
    SMART PRICE TRACKER API SERVER
    ====================================================================
    
    API Documentation:
    - POST   /api/v1/products              - Add new product
    - GET    /api/v1/products              - List all products
    - GET    /api/v1/products/<id>         - Get product details
    - GET    /api/v1/products/<id>/prices  - Get price history
    - GET    /api/v1/products/<id>/prediction - ML price prediction
    - GET    /api/v1/products/<id>/anomaly - Detect anomalies
    - GET    /api/v1/alerts                - Get pending alerts
    - POST   /api/v1/scrape                - Trigger scraping
    - GET    /api/v1/report                - Generate report
    - GET    /api/v1/health                - Health check
    - GET    /api/v1/metrics               - System metrics
    
    Authentication: Include 'X-API-Key' header in requests
    
    ====================================================================
    """)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
