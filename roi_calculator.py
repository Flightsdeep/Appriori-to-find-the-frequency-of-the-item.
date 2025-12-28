from typing import Dict, List, Tuple
from store_layout import StoreLayout
import numpy as np

class ROICalculator:
    def __init__(self, store_layout: StoreLayout):
        self.store_layout = store_layout

    def calculate_product_roi(self, product_id: str, shelf_location: Dict,
                            product_data: Dict, sales_data: Dict) -> Dict:
        """Calculate ROI for a specific product placement"""
        # Get shelf metrics
        traffic_score = shelf_location.get('traffic_score', 0)
        association_score = shelf_location.get('association_score', 0)
        
        # Get product metrics
        price = product_data.get('price', 0)
        cost = product_data.get('cost', price * 0.6)  # Estimate cost if not provided
        margin = price - cost
        
        # Get sales metrics
        baseline_sales = sales_data.get('baseline_sales', 0)
        current_sales = sales_data.get('current_sales', 0)
        
        # Calculate traffic impact
        traffic_multiplier = 1 + (traffic_score * 0.5)  # 50% max impact from traffic
        
        # Calculate association impact
        association_multiplier = 1 + (association_score * 0.3)  # 30% max impact from associations
        
        # Calculate expected sales
        expected_sales = baseline_sales * traffic_multiplier * association_multiplier
        
        # Calculate ROI metrics
        sales_lift = expected_sales - baseline_sales
        revenue_lift = sales_lift * price
        profit_lift = sales_lift * margin
        
        # Calculate implementation costs
        relocation_cost = self._calculate_relocation_cost(product_data)
        
        # Calculate ROI percentage
        if relocation_cost > 0:
            roi_percentage = (profit_lift / relocation_cost) * 100
        else:
            roi_percentage = float('inf')
        
        return {
            'product_id': product_id,
            'baseline_sales': baseline_sales,
            'expected_sales': expected_sales,
            'sales_lift': sales_lift,
            'revenue_lift': revenue_lift,
            'profit_lift': profit_lift,
            'relocation_cost': relocation_cost,
            'roi_percentage': roi_percentage,
            'traffic_impact': traffic_multiplier - 1,  # Convert to percentage increase
            'association_impact': association_multiplier - 1,  # Convert to percentage increase
        }

    def _calculate_relocation_cost(self, product_data: Dict) -> float:
        """Calculate the cost of relocating a product"""
        # Base relocation cost
        base_cost = 10  # Base cost for any relocation
        
        # Add costs based on product attributes
        weight = product_data.get('weight', 1)  # in kg
        fragile = product_data.get('fragile', False)
        requires_cooling = product_data.get('requires_cooling', False)
        
        # Weight factor
        weight_cost = weight * 2  # $2 per kg
        
        # Special handling costs
        special_handling_cost = 0
        if fragile:
            special_handling_cost += 15
        if requires_cooling:
            special_handling_cost += 25
        
        return base_cost + weight_cost + special_handling_cost

    def calculate_layout_change_roi(self, current_layout: Dict, proposed_layout: Dict,
                                  product_catalog: Dict, sales_data: Dict) -> Dict:
        """Calculate ROI for entire layout change"""
        total_relocation_cost = 0
        total_profit_lift = 0
        product_rois = []
        
        # Calculate ROI for each product that would be moved
        for shelf in proposed_layout.get('shelves', []):
            product_id = shelf.get('product_id')
            if not product_id:
                continue
                
            # Find current shelf location
            current_shelf = None
            for current in current_layout.get('shelves', []):
                if current.get('product_id') == product_id:
                    current_shelf = current
                    break
            
            # Skip if product hasn't moved
            if (current_shelf and current_shelf.get('x') == shelf.get('x') and 
                current_shelf.get('y') == shelf.get('y')):
                continue
            
            # Calculate individual product ROI
            roi_data = self.calculate_product_roi(
                product_id,
                shelf,
                product_catalog.get(product_id, {}),
                sales_data.get(product_id, {})
            )
            
            product_rois.append(roi_data)
            total_relocation_cost += roi_data['relocation_cost']
            total_profit_lift += roi_data['profit_lift']
        
        # Calculate overall ROI
        if total_relocation_cost > 0:
            overall_roi_percentage = (total_profit_lift / total_relocation_cost) * 100
        else:
            overall_roi_percentage = float('inf')
        
        return {
            'overall_roi_percentage': overall_roi_percentage,
            'total_profit_lift': total_profit_lift,
            'total_relocation_cost': total_relocation_cost,
            'product_rois': product_rois,
            'number_of_changes': len(product_rois),
            'average_profit_lift': total_profit_lift / len(product_rois) if product_rois else 0,
            'payback_period_days': (total_relocation_cost / total_profit_lift * 365) if total_profit_lift > 0 else float('inf')
        }

    def generate_optimization_scenarios(self, n_scenarios: int = 3) -> List[Dict]:
        """Generate different layout optimization scenarios with ROI calculations"""
        scenarios = []
        current_layout = self.store_layout.save_layout()
        
        # Generate scenarios with different optimization priorities
        optimization_priorities = [
            {'traffic': 0.7, 'association': 0.3},  # Traffic-focused
            {'traffic': 0.3, 'association': 0.7},  # Association-focused
            {'traffic': 0.5, 'association': 0.5}   # Balanced approach
        ]
        
        for priority in optimization_priorities[:n_scenarios]:
            # Create a new layout based on priority weights
            new_layout = self._generate_optimized_layout(priority)
            
            # Calculate ROI for this scenario
            roi_data = self.calculate_layout_change_roi(
                current_layout,
                new_layout,
                self.product_catalog,
                self.sales_data
            )
            
            scenarios.append({
                'name': f"{'Traffic' if priority['traffic'] > priority['association'] else 'Association'} Focused Layout",
                'priority_weights': priority,
                'layout': new_layout,
                'roi_data': roi_data
            })
        
        return scenarios

    def _generate_optimized_layout(self, priority_weights: Dict) -> Dict:
        """Generate an optimized layout based on given priority weights"""
        # Copy current layout
        optimized_layout = self.store_layout.save_layout()
        
        # Calculate combined scores for each shelf
        shelf_scores = []
        for shelf in optimized_layout['shelves']:
            combined_score = (
                shelf.get('traffic_score', 0) * priority_weights['traffic'] +
                shelf.get('association_score', 0) * priority_weights['association']
            )
            shelf_scores.append((shelf, combined_score))
        
        # Sort shelves by combined score
        shelf_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Reassign products to optimized locations
        products = [shelf['product_id'] for shelf in optimized_layout['shelves'] 
                   if shelf.get('product_id')]
        products.sort(key=lambda p: self.product_catalog.get(p, {}).get('price', 0),
                     reverse=True)  # Sort by price to prioritize high-value products
        
        # Clear current assignments
        for shelf in optimized_layout['shelves']:
            shelf['product_id'] = None
        
        # Assign products to best locations
        for product_id, (shelf, _) in zip(products, shelf_scores):
            shelf['product_id'] = product_id
        
        return optimized_layout