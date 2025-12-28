from store_layout import StoreLayout
from layout_visualizer import LayoutVisualizer
from roi_calculator import ROICalculator
from flask import jsonify

# Initialize layout components
store_layout = StoreLayout()
layout_visualizer = LayoutVisualizer(store_layout)
roi_calculator = ROICalculator(store_layout)

@app.route('/api/layout/current', methods=['GET'])
def get_current_layout():
    """Get current store layout"""
    layout_metrics = store_layout.get_layout_metrics()
    return jsonify({
        'metrics': layout_metrics,
        'shelves': [vars(shelf) for shelf in store_layout.shelves]
    })

@app.route('/api/layout/optimize', methods=['POST'])
def optimize_layout():
    """Generate optimized layout based on transaction data"""
    # Get all transactions for analysis
    transactions = load_transactions(DATASET_PATH)
    user_transactions = session_manager.get_all_transactions()
    all_transactions = transactions + user_transactions
    
    # Train recommendation engine to get association rules
    recommendation_engine.train_from_transactions(all_transactions)
    rules = [(rule[0], rule[1], rule[2]) for rule in recommendation_engine.rules]
    
    # Get current product placement
    products = [shelf.product_id for shelf in store_layout.shelves 
               if shelf.product_id is not None]
    
    # Optimize layout
    new_assignments = store_layout.optimize_product_placement(products, rules)
    
    # Calculate ROI
    roi_data = roi_calculator.calculate_layout_change_roi(
        store_layout.save_layout(),
        {'shelves': [vars(shelf) for shelf in store_layout.shelves]},
        product_catalog.products,
        {'sales_data': {}}  # Add actual sales data here when available
    )
    
    return jsonify({
        'assignments': [(p, vars(s)) for p, s in new_assignments],
        'roi_analysis': roi_data
    })

@app.route('/api/layout/heatmap', methods=['GET'])
def get_layout_heatmap():
    """Get store layout heatmap visualization"""
    heatmap_type = request.args.get('type', 'combined')
    
    if heatmap_type == 'traffic':
        heatmap_data = store_layout.traffic_heatmap.tolist()
    elif heatmap_type == 'association':
        heatmap_data = store_layout.association_heatmap.tolist()
    else:
        # Combined heatmap
        heatmap_data = ((store_layout.traffic_heatmap + 
                        store_layout.association_heatmap) / 2).tolist()
    
    return jsonify({
        'heatmap_data': heatmap_data,
        'shelves': [vars(shelf) for shelf in store_layout.shelves]
    })

@app.route('/api/layout/roi-scenarios', methods=['GET'])
def get_roi_scenarios():
    """Get different layout optimization scenarios with ROI analysis"""
    n_scenarios = int(request.args.get('scenarios', 3))
    scenarios = roi_calculator.generate_optimization_scenarios(n_scenarios)
    return jsonify({'scenarios': scenarios})

@app.route('/api/layout/update', methods=['POST'])
def update_layout():
    """Update store layout with new shelf positions"""
    data = request.get_json(force=True)
    new_shelves = data.get('shelves', [])
    
    # Update shelf positions
    store_layout.shelves = [
        ShelfLocation(**shelf) for shelf in new_shelves
    ]
    store_layout.save_layout()
    
    # Recalculate metrics
    layout_metrics = store_layout.get_layout_metrics()
    
    return jsonify({
        'success': True,
        'metrics': layout_metrics
    })

# Update the index.html route to serve our visualization
@app.route('/')
def serve_index():
    """Serve the main application page"""
    return send_from_directory('.', 'index.html')