import json
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

@dataclass
class ShelfLocation:
    x: int
    y: int
    width: int
    height: int
    product_id: Optional[str] = None
    traffic_score: float = 0.0
    association_score: float = 0.0

class StoreLayout:
    def __init__(self, width: int = 50, height: int = 30):
        self.width = width
        self.height = height
        self.shelves: List[ShelfLocation] = []
        self.traffic_heatmap = np.zeros((height, width))
        self.association_heatmap = np.zeros((height, width))
        self.load_layout()
    
    def load_layout(self, filename: str = "store_layout.json"):
        """Load store layout from JSON file"""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                self.width = data.get('width', self.width)
                self.height = data.get('height', self.height)
                self.shelves = [ShelfLocation(**shelf) for shelf in data.get('shelves', [])]
                self.traffic_heatmap = np.array(data.get('traffic_heatmap', self.traffic_heatmap.tolist()))
                self.association_heatmap = np.array(data.get('association_heatmap', self.association_heatmap.tolist()))
        except FileNotFoundError:
            self._create_default_layout()
    
    def save_layout(self, filename: str = "store_layout.json"):
        """Save store layout to JSON file"""
        data = {
            'width': self.width,
            'height': self.height,
            'shelves': [vars(shelf) for shelf in self.shelves],
            'traffic_heatmap': self.traffic_heatmap.tolist(),
            'association_heatmap': self.association_heatmap.tolist()
        }
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

    def _create_default_layout(self):
        """Create a default store layout with basic shelf arrangement"""
        # Create main aisles
        aisle_width = 3
        shelf_depth = 2
        
        # Create horizontal shelves
        for y in range(5, self.height-5, 8):
            # Left side shelves
            self.shelves.append(ShelfLocation(x=5, y=y, width=15, height=shelf_depth))
            # Right side shelves
            self.shelves.append(ShelfLocation(x=self.width-20, y=y, width=15, height=shelf_depth))

        self.save_layout()

    def update_traffic_heatmap(self, transactions: List[List[str]], product_locations: Dict[str, ShelfLocation]):
        """Update traffic heatmap based on transaction data"""
        decay_factor = 0.1  # Heat decay rate per unit distance
        
        for transaction in transactions:
            # Calculate paths between products in transaction
            for i in range(len(transaction)-1):
                prod1, prod2 = transaction[i], transaction[i+1]
                if prod1 in product_locations and prod2 in product_locations:
                    loc1, loc2 = product_locations[prod1], product_locations[prod2]
                    # Update path heat using line-of-sight path
                    self._add_path_heat(loc1, loc2, decay_factor)
    
    def _add_path_heat(self, loc1: ShelfLocation, loc2: ShelfLocation, decay: float):
        """Add heat to the path between two locations"""
        x1, y1 = loc1.x + loc1.width//2, loc1.y + loc1.height//2
        x2, y2 = loc2.x + loc2.width//2, loc2.y + loc2.height//2
        
        # Create line of points between locations
        points = self._get_line_points(x1, y1, x2, y2)
        
        # Add heat to each point with distance decay
        for x, y in points:
            if 0 <= x < self.width and 0 <= y < self.height:
                dist = np.sqrt((x-x1)**2 + (y-y1)**2)
                heat = 1.0 / (1.0 + decay * dist)
                self.traffic_heatmap[y, x] += heat

    def _get_line_points(self, x1: int, y1: int, x2: int, y2: int) -> List[Tuple[int, int]]:
        """Get all points on a line between two coordinates using Bresenham's algorithm"""
        points = []
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        x, y = x1, y1
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        
        if dx > dy:
            err = dx / 2.0
            while x != x2:
                points.append((x, y))
                err -= dy
                if err < 0:
                    y += sy
                    err += dx
                x += sx
        else:
            err = dy / 2.0
            while y != y2:
                points.append((x, y))
                err -= dx
                if err < 0:
                    x += sx
                    err += dy
                y += sy
                
        points.append((x, y))
        return points

    def update_association_heatmap(self, rules: List[Tuple[List[str], List[str], float]], 
                                 product_locations: Dict[str, ShelfLocation]):
        """Update association heatmap based on association rules"""
        self.association_heatmap.fill(0)
        
        for antecedent, consequent, confidence in rules:
            # For each product pair in the rule
            for prod1 in antecedent:
                for prod2 in consequent:
                    if prod1 in product_locations and prod2 in product_locations:
                        loc1, loc2 = product_locations[prod1], product_locations[prod2]
                        # Add association strength to the area between products
                        self._add_association_strength(loc1, loc2, confidence)

    def _add_association_strength(self, loc1: ShelfLocation, loc2: ShelfLocation, strength: float):
        """Add association strength between two product locations"""
        x1, y1 = loc1.x + loc1.width//2, loc1.y + loc1.height//2
        x2, y2 = loc2.x + loc2.width//2, loc2.y + loc2.height//2
        
        # Create a gaussian distribution of association strength
        sigma = 2.0  # Spread of the association effect
        for x in range(min(x1, x2)-3, max(x1, x2)+4):
            for y in range(min(y1, y2)-3, max(y1, y2)+4):
                if 0 <= x < self.width and 0 <= y < self.height:
                    dist = np.sqrt((x-x1)**2 + (y-y1)**2) + np.sqrt((x-x2)**2 + (y-y2)**2)
                    value = strength * np.exp(-dist**2 / (2*sigma**2))
                    self.association_heatmap[y, x] += value

    def calculate_shelf_scores(self):
        """Calculate traffic and association scores for each shelf"""
        for shelf in self.shelves:
            # Calculate average traffic score for the shelf area
            traffic_sum = np.sum(self.traffic_heatmap[
                shelf.y:shelf.y+shelf.height,
                shelf.x:shelf.x+shelf.width
            ])
            shelf.traffic_score = traffic_sum / (shelf.width * shelf.height)
            
            # Calculate average association score for the shelf area
            assoc_sum = np.sum(self.association_heatmap[
                shelf.y:shelf.y+shelf.height,
                shelf.x:shelf.x+shelf.width
            ])
            shelf.association_score = assoc_sum / (shelf.width * shelf.height)

    def get_layout_metrics(self) -> Dict:
        """Get various metrics about the current layout"""
        self.calculate_shelf_scores()
        
        total_shelf_area = sum(shelf.width * shelf.height for shelf in self.shelves)
        utilized_shelves = sum(1 for shelf in self.shelves if shelf.product_id is not None)
        
        return {
            'total_shelf_area': total_shelf_area,
            'number_of_shelves': len(self.shelves),
            'utilized_shelves': utilized_shelves,
            'utilization_rate': utilized_shelves / len(self.shelves) if self.shelves else 0,
            'average_traffic_score': np.mean([shelf.traffic_score for shelf in self.shelves]),
            'average_association_score': np.mean([shelf.association_score for shelf in self.shelves]),
        }

    def optimize_product_placement(self, products: List[str], rules: List[Tuple[List[str], List[str], float]]):
        """Optimize product placement based on traffic and association patterns"""
        # Update heatmaps
        product_locations = {shelf.product_id: shelf for shelf in self.shelves if shelf.product_id}
        self.update_association_heatmap(rules, product_locations)
        
        # Calculate scores for each shelf
        self.calculate_shelf_scores()
        
        # Sort shelves by combined score (traffic + association)
        available_shelves = [s for s in self.shelves if not s.product_id]
        available_shelves.sort(key=lambda s: s.traffic_score + s.association_score, reverse=True)
        
        # Assign products to best available shelves
        assignments = []
        for product in products:
            if available_shelves:
                best_shelf = available_shelves.pop(0)
                best_shelf.product_id = product
                assignments.append((product, best_shelf))
        
        self.save_layout()
        return assignments