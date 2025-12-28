import json
import os
from typing import Dict, List, Optional

class ProductCatalog:
    def __init__(self, catalog_file="products.json"):
        self.catalog_file = catalog_file
        self.products = {}
        self.load_catalog()
    
    def load_catalog(self):
        """Load product catalog from JSON file"""
        if os.path.exists(self.catalog_file):
            try:
                with open(self.catalog_file, 'r') as f:
                    data = json.load(f)
                    self.products = {p['id']: p for p in data.get('products', [])}
            except (json.JSONDecodeError, KeyError):
                self.products = {}
        
        # If no catalog exists, create a sample one
        if not self.products:
            self._create_sample_catalog()
    
    def save_catalog(self):
        """Save product catalog to JSON file"""
        data = {'products': list(self.products.values())}
        with open(self.catalog_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def _create_sample_catalog(self):
        """Create a sample product catalog matching grocery items"""
        sample_products = [
            {'id': 'milk', 'name': 'Organic Whole Milk', 'price': 4.99, 'category': 'Dairy', 'description': 'Fresh organic whole milk, 1 gallon'},
            {'id': 'bread', 'name': 'Artisan Sourdough Bread', 'price': 5.49, 'category': 'Bakery', 'description': 'Freshly baked sourdough bread'},
            {'id': 'butter', 'name': 'European Style Butter', 'price': 6.99, 'category': 'Dairy', 'description': 'Premium European style butter, unsalted'},
            {'id': 'eggs', 'name': 'Free Range Eggs', 'price': 5.99, 'category': 'Dairy', 'description': 'Farm fresh free range eggs, dozen'},
            {'id': 'cheese', 'name': 'Aged Cheddar Cheese', 'price': 8.99, 'category': 'Dairy', 'description': 'Sharp aged cheddar cheese, 8oz block'},
            {'id': 'yogurt', 'name': 'Greek Yogurt', 'price': 1.99, 'category': 'Dairy', 'description': 'Creamy Greek yogurt, vanilla flavor'},
            {'id': 'beer', 'name': 'Craft IPA Beer', 'price': 12.99, 'category': 'Beverages', 'description': 'Local craft IPA, 6-pack'},
            {'id': 'wine', 'name': 'Cabernet Sauvignon', 'price': 18.99, 'category': 'Beverages', 'description': 'Premium red wine, 750ml bottle'},
            {'id': 'apples', 'name': 'Honeycrisp Apples', 'price': 3.99, 'category': 'Produce', 'description': 'Fresh Honeycrisp apples, per lb'},
            {'id': 'bananas', 'name': 'Organic Bananas', 'price': 1.49, 'category': 'Produce', 'description': 'Organic bananas, per lb'},
            {'id': 'oranges', 'name': 'Navel Oranges', 'price': 2.99, 'category': 'Produce', 'description': 'Sweet navel oranges, per lb'},
            {'id': 'tomatoes', 'name': 'Roma Tomatoes', 'price': 2.49, 'category': 'Produce', 'description': 'Fresh Roma tomatoes, per lb'},
            {'id': 'onions', 'name': 'Yellow Onions', 'price': 1.99, 'category': 'Produce', 'description': 'Yellow cooking onions, 3lb bag'},
            {'id': 'potatoes', 'name': 'Russet Potatoes', 'price': 3.49, 'category': 'Produce', 'description': 'Russet potatoes, 5lb bag'},
            {'id': 'carrots', 'name': 'Baby Carrots', 'price': 2.99, 'category': 'Produce', 'description': 'Fresh baby carrots, 2lb bag'},
            {'id': 'lettuce', 'name': 'Romaine Lettuce', 'price': 2.49, 'category': 'Produce', 'description': 'Fresh romaine lettuce hearts'},
            {'id': 'chicken', 'name': 'Organic Chicken Breast', 'price': 9.99, 'category': 'Meat', 'description': 'Boneless organic chicken breast, per lb'},
            {'id': 'beef', 'name': 'Ground Beef', 'price': 7.99, 'category': 'Meat', 'description': '85% lean ground beef, per lb'},
            {'id': 'fish', 'name': 'Atlantic Salmon', 'price': 12.99, 'category': 'Seafood', 'description': 'Fresh Atlantic salmon fillet, per lb'},
            {'id': 'pasta', 'name': 'Italian Pasta', 'price': 2.99, 'category': 'Pantry', 'description': 'Premium Italian pasta, 1lb box'},
            {'id': 'rice', 'name': 'Jasmine Rice', 'price': 4.99, 'category': 'Pantry', 'description': 'Fragrant jasmine rice, 2lb bag'},
            {'id': 'cereal', 'name': 'Whole Grain Cereal', 'price': 5.49, 'category': 'Breakfast', 'description': 'Healthy whole grain cereal'},
            {'id': 'coffee', 'name': 'Premium Coffee Beans', 'price': 13.99, 'category': 'Beverages', 'description': 'Single origin coffee beans, 12oz'},
            {'id': 'tea', 'name': 'Earl Grey Tea', 'price': 7.99, 'category': 'Beverages', 'description': 'Premium Earl Grey tea, 20 bags'},
            {'id': 'sugar', 'name': 'Organic Cane Sugar', 'price': 3.99, 'category': 'Pantry', 'description': 'Organic cane sugar, 2lb bag'},
            {'id': 'salt', 'name': 'Sea Salt', 'price': 2.99, 'category': 'Pantry', 'description': 'Fine sea salt, 26oz container'},
            {'id': 'olive_oil', 'name': 'Extra Virgin Olive Oil', 'price': 11.99, 'category': 'Pantry', 'description': 'Cold-pressed extra virgin olive oil, 500ml'},
            {'id': 'flour', 'name': 'All-Purpose Flour', 'price': 3.49, 'category': 'Baking', 'description': 'Unbleached all-purpose flour, 5lb bag'},
            {'id': 'soap', 'name': 'Natural Hand Soap', 'price': 4.99, 'category': 'Personal Care', 'description': 'Natural moisturizing hand soap'},
            {'id': 'shampoo', 'name': 'Organic Shampoo', 'price': 8.99, 'category': 'Personal Care', 'description': 'Sulfate-free organic shampoo'},
            {'id': 'toothpaste', 'name': 'Whitening Toothpaste', 'price': 4.49, 'category': 'Personal Care', 'description': 'Fluoride whitening toothpaste'},
            {'id': 'tissues', 'name': 'Facial Tissues', 'price': 3.99, 'category': 'Household', 'description': 'Soft facial tissues, 3-pack'}
        ]
        
        self.products = {p['id']: p for p in sample_products}
        self.save_catalog()
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get product by ID"""
        return self.products.get(product_id)
    
    def get_products_by_ids(self, product_ids: List[str]) -> List[Dict]:
        """Get multiple products by their IDs"""
        return [self.products[pid] for pid in product_ids if pid in self.products]
    
    def search_products(self, query: str, limit: int = 10) -> List[Dict]:
        """Search products by name or description"""
        query = query.lower()
        results = []
        
        for product in self.products.values():
            if (query in product['name'].lower() or 
                query in product.get('description', '').lower() or
                query in product.get('category', '').lower()):
                results.append(product)
        
        return results[:limit]
    
    def get_products_by_category(self, category: str) -> List[Dict]:
        """Get all products in a category"""
        return [p for p in self.products.values() if p.get('category') == category]
    
    def get_all_categories(self) -> List[str]:
        """Get all unique categories"""
        categories = set()
        for product in self.products.values():
            if 'category' in product:
                categories.add(product['category'])
        return sorted(list(categories))
    
    def add_product(self, product: Dict) -> bool:
        """Add a new product to the catalog"""
        if 'id' not in product:
            return False
        
        self.products[product['id']] = product
        self.save_catalog()
        return True
    
    def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update an existing product"""
        if product_id not in self.products:
            return False
        
        self.products[product_id].update(updates)
        self.save_catalog()
        return True