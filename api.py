import random
import numpy as np
import pandas as pd
import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from apriori_algorithm import AprioriAlgorithm, load_transactions
from recommendation_engine import RecommendationEngine
from product_catalog import ProductCatalog
from user_sessions import UserSessionManager
from store_layout import StoreLayout, ShelfLocation
from layout_visualizer import LayoutVisualizer
from roi_calculator import ROICalculator

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# Initialize components
product_catalog = ProductCatalog()
session_manager = UserSessionManager()
recommendation_engine = RecommendationEngine()
store_layout = StoreLayout()
layout_visualizer = LayoutVisualizer(store_layout)
roi_calculator = ROICalculator(store_layout)

DATASET_PATH = "grocery_transactions.csv"

def generate_grocery_transactions(n_transactions=10000, seed=42):
    """
    Generate grocery store transactions in list format
    Returns list of lists where each inner list contains items in a transaction
    """
    random.seed(seed)
    np.random.seed(seed)
    
    # Define grocery items with realistic probabilities
    grocery_items = {
        'milk': 0.45, 'bread': 0.4, 'butter': 0.25, 'eggs': 0.35,
        'cheese': 0.3, 'yogurt': 0.28, 'beer': 0.2, 'wine': 0.15,
        'apples': 0.32, 'bananas': 0.38, 'oranges': 0.25, 'tomatoes': 0.22,
        'onions': 0.28, 'potatoes': 0.3, 'carrots': 0.2, 'lettuce': 0.18,
        'chicken': 0.35, 'beef': 0.25, 'fish': 0.15, 'pasta': 0.22,
        'rice': 0.2, 'cereal': 0.3, 'coffee': 0.25, 'tea': 0.2,
        'sugar': 0.18, 'salt': 0.15, 'olive_oil': 0.12, 'flour': 0.15,
        'soap': 0.2, 'shampoo': 0.12, 'toothpaste': 0.1, 'tissues': 0.15
    }
    
    # Define item associations (items that are often bought together)
    associations = [
        (['bread', 'butter'], 0.6),
        (['milk', 'cereal'], 0.5),
        (['milk', 'bread', 'butter'], 0.4),
        (['beer', 'bread'], 0.3),
        (['apples', 'bananas'], 0.45),
        (['tomatoes', 'onions', 'lettuce'], 0.35),
        (['chicken', 'potatoes', 'carrots'], 0.4),
        (['pasta', 'tomatoes'], 0.5),
        (['coffee', 'sugar'], 0.3),
        (['soap', 'shampoo'], 0.25),
        (['yogurt', 'bananas'], 0.3),
        (['eggs', 'bread'], 0.35),
        (['milk', 'eggs', 'bread'], 0.3),
        (['wine', 'cheese'], 0.25)
    ]
    
    transactions = []
    
    for i in range(n_transactions):
        transaction = set()
        
        # Add items based on individual probabilities
        for item, prob in grocery_items.items():
            if random.random() < prob:
                transaction.add(item)
        
        # Add associated items with higher probability if base items are present
        for items_group, assoc_prob in associations:
            # Check if any items from the group are already in transaction
            if any(item in transaction for item in items_group):
                if random.random() < assoc_prob:
                    # Add remaining items from the group with 70% probability each
                    for item in items_group:
                        if random.random() < 0.7:
                            transaction.add(item)
        
        # Convert to list and ensure reasonable transaction size
        transaction_list = list(transaction)
        
        # Ensure minimum 1 item per transaction
        if len(transaction_list) == 0:
            transaction_list = [random.choice(list(grocery_items.keys()))]
        
        # Limit maximum items to 15 per transaction
        if len(transaction_list) > 15:
            transaction_list = random.sample(transaction_list, 15)
        
        # Sort items for consistency
        transaction_list.sort()
        transactions.append(transaction_list)
    
    return transactions

def save_transactions_to_csv(transactions, filename="grocery_transactions.csv"):
    """Save transactions to a CSV file"""
    # Pad transactions with None to make them all the same length for the DataFrame
    max_len = max(len(t) for t in transactions) if transactions else 0
    df = pd.DataFrame([t + [None] * (max_len - len(t)) for t in transactions])
    df.to_csv(filename, index=False, header=False)
    print(f"Transactions saved to {filename}")

def print_sample_transactions(transactions, n_samples=10):
    """Print sample transactions"""
    print(f"Sample transactions (first {n_samples}):")
    for i, transaction in enumerate(transactions[:n_samples]):
        print(f"Transaction {i+1}: {transaction}")

def get_transaction_statistics(transactions):
    """Get basic statistics about the transactions"""
    lengths = [len(t) for t in transactions]
    unique_items = set()
    for transaction in transactions:
        unique_items.update(transaction)
    
    print(f"\n=== TRANSACTION STATISTICS ===")
    print(f"Total transactions: {len(transactions)}")
    print(f"Total unique items: {len(unique_items)}")
    print(f"Average items per transaction: {np.mean(lengths):.2f}")
    print(f"Min items per transaction: {np.min(lengths)}")
    print(f"Max items per transaction: {np.max(lengths)}")
    
    # Most frequent items
    item_counts = {}
    for transaction in transactions:
        for item in transaction:
            item_counts[item] = item_counts.get(item, 0) + 1
    
    print(f"\nTop 10 most frequent items:")
    sorted_items = sorted(item_counts.items(), key=lambda x: x[1], reverse=True)
    for item, count in sorted_items[:10]:
        support = count / len(transactions)
        print(f"  {item}: {count} transactions ({support:.3f} support)")

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/api/run', methods=['POST'])
def run_apriori_api():
    payload = request.get_json(force=True) or {}
    try:
        min_support = float(payload.get('min_support', 0.2))
        min_confidence = float(payload.get('min_confidence', 0.6))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid min_support or min_confidence"}), 400

    try:
        transactions = load_transactions(DATASET_PATH)
        apriori = AprioriAlgorithm(transactions, min_support, min_confidence)
        frequent_itemsets, support_data = apriori.run_apriori()
        rules = apriori.generate_association_rules()

        itemsets_out = []
        for k, sets in frequent_itemsets.items():
            for itemset in sets:
                itemsets_out.append({
                    'k': k,
                    'items': list(itemset),
                    'support': support_data[itemset]
                })

        rules_out = []
        for antecedent, consequent, confidence in rules:
            rules_out.append({
                'antecedent': list(antecedent),
                'consequent': list(consequent),
                'confidence': confidence,
                'support': support_data[antecedent.union(consequent)]
            })

        return jsonify({'frequent_itemsets': itemsets_out, 'rules': rules_out})
    except FileNotFoundError:
        return jsonify({"error": f"Dataset not found at {DATASET_PATH}"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Recommendation API endpoints
@app.route('/api/session', methods=['POST'])
def create_session():
    """Create a new user session"""
    data = request.get_json(force=True) or {}
    user_id = data.get('user_id')
    session_id = session_manager.create_session(user_id)
    return jsonify({'session_id': session_id})

@app.route('/api/products', methods=['GET'])
def get_products():
    """Get products with optional search and category filtering"""
    query = request.args.get('search', '')
    category = request.args.get('category', '')
    limit = int(request.args.get('limit', 20))
    
    if query:
        products = product_catalog.search_products(query, limit)
    elif category:
        products = product_catalog.get_products_by_category(category)[:limit]
    else:
        products = list(product_catalog.products.values())[:limit]
    
    return jsonify({'products': products})

@app.route('/api/products/<product_id>', methods=['GET'])
def get_product(product_id):
    """Get a specific product and track view"""
    session_id = request.args.get('session_id')
    product = product_catalog.get_product(product_id)
    
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    # Track product view
    if session_id:
        session_manager.add_viewed_product(session_id, product_id)
    
    return jsonify({'product': product})

@app.route('/api/cart/<session_id>', methods=['GET'])
def get_cart(session_id):
    """Get user's cart contents"""
    session = session_manager.get_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    cart_products = product_catalog.get_products_by_ids(session['cart_items'])
    return jsonify({
        'cart_items': session['cart_items'],
        'products': cart_products
    })

@app.route('/api/cart/<session_id>/add', methods=['POST'])
def add_to_cart(session_id):
    """Add product to cart"""
    data = request.get_json(force=True)
    if not data or 'product_id' not in data:
        return jsonify({'error': 'Product ID required'}), 400
    
    product_id = data['product_id']
    
    # Verify product exists
    if not product_catalog.get_product(product_id):
        return jsonify({'error': 'Product not found'}), 404
    
    success = session_manager.add_to_cart(session_id, product_id)
    if not success:
        return jsonify({'error': 'Session not found'}), 404
    
    return jsonify({'success': True})

@app.route('/api/cart/<session_id>/remove', methods=['POST'])
def remove_from_cart(session_id):
    """Remove product from cart"""
    data = request.get_json(force=True)
    if not data or 'product_id' not in data:
        return jsonify({'error': 'Product ID required'}), 400
    
    success = session_manager.remove_from_cart(session_id, data['product_id'])
    if not success:
        return jsonify({'error': 'Session not found'}), 404
    
    return jsonify({'success': True})

@app.route('/api/recommendations/<session_id>', methods=['GET'])
def get_recommendations(session_id):
    """Get personalized recommendations based on cart"""
    session = session_manager.get_session(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    
    # Train recommendation engine with all available data
    all_transactions = load_transactions(DATASET_PATH)
    user_transactions = session_manager.get_all_transactions()
    all_transactions.extend(user_transactions)
    
    recommendation_engine.train_from_transactions(all_transactions)
    
    # Get recommendations
    cart_items = session['cart_items']
    max_recs = int(request.args.get('limit', 5))
    recommended_ids = recommendation_engine.get_recommendations(cart_items, max_recs)
    
    # Get product details
    recommended_products = product_catalog.get_products_by_ids(recommended_ids)
    
    # Track recommendations shown
    for product_id in recommended_ids:
        session_manager.track_recommendation_shown(session_id, product_id, 'cart_recommendations')
    
    # Get explanations
    recommendations_with_explanations = []
    for product in recommended_products:
        explanation = recommendation_engine.get_recommendation_explanation(cart_items, product['id'])
        recommendations_with_explanations.append({
            **product,
            'explanation': explanation
        })
    
    return jsonify({
        'recommendations': recommendations_with_explanations,
        'cart_items': cart_items
    })

@app.route('/api/products/<product_id>/frequently-bought-together', methods=['GET'])
def get_frequently_bought_together(product_id):
    """Get items frequently bought together with a specific product"""
    session_id = request.args.get('session_id')
    
    # Train recommendation engine
    all_transactions = load_transactions(DATASET_PATH)
    user_transactions = session_manager.get_all_transactions()
    all_transactions.extend(user_transactions)
    
    recommendation_engine.train_from_transactions(all_transactions)
    
    # Get frequently bought together items
    together_ids = recommendation_engine.get_frequently_bought_together(product_id, 3)
    together_products = product_catalog.get_products_by_ids(together_ids)
    
    # Track recommendations shown
    if session_id:
        for pid in together_ids:
            session_manager.track_recommendation_shown(session_id, pid, 'frequently_bought_together')
    
    return jsonify({
        'product_id': product_id,
        'frequently_bought_together': together_products
    })

@app.route('/api/recommendations/<session_id>/click', methods=['POST'])
def track_recommendation_click(session_id):
    """Track when user clicks on a recommendation"""
    data = request.get_json(force=True)
    if not data or 'product_id' not in data:
        return jsonify({'error': 'Product ID required'}), 400
    
    product_id = data['product_id']
    context = data.get('context', 'unknown')
    
    success = session_manager.track_recommendation_clicked(session_id, product_id, context)
    if not success:
        return jsonify({'error': 'Session not found'}), 404
    
    return jsonify({'success': True})

@app.route('/api/purchase/<session_id>', methods=['POST'])
def record_purchase(session_id):
    """Record a purchase transaction"""
    data = request.get_json(force=True)
    if not data or 'product_ids' not in data:
        return jsonify({'error': 'Product IDs required'}), 400
    
    product_ids = data['product_ids']
    success = session_manager.record_purchase(session_id, product_ids)
    
    if not success:
        return jsonify({'error': 'Session not found'}), 404
    
    return jsonify({'success': True})

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all product categories"""
    categories = product_catalog.get_all_categories()
    return jsonify({'categories': categories})

if __name__ == "__main__":
    # Generate dataset if it doesn't exist
    if not os.path.exists(DATASET_PATH):
        print(f"Dataset not found. Generating a new one at '{DATASET_PATH}'...")
        transactions = generate_grocery_transactions()
        save_transactions_to_csv(transactions, DATASET_PATH)
        print("Dataset generated successfully.")
    
    print("Starting E-commerce Recommendation Engine...")
    print("Available endpoints:")
    print("- POST /api/session - Create user session")
    print("- GET /api/products - Browse products")
    print("- GET /api/recommendations/<session_id> - Get personalized recommendations")
    print("- POST /api/cart/<session_id>/add - Add to cart")
    print("- GET /api/cart/<session_id> - View cart")
    
    app.run(host='127.0.0.1', port=5000, debug=True)