import json
import pandas as pd
from collections import defaultdict, Counter
from apriori_algorithm import AprioriAlgorithm, load_transactions
from itertools import combinations

class RecommendationEngine:
    def __init__(self, min_support=0.01, min_confidence=0.3):
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.rules = []
        self.support_data = {}
        self.item_popularity = {}
        
    def train_from_transactions(self, transactions):
        """Train the recommendation engine from transaction data"""
        if not transactions:
            return
            
        # Calculate item popularity
        item_counts = Counter()
        for transaction in transactions:
            item_counts.update(transaction)
        
        total_transactions = len(transactions)
        self.item_popularity = {
            item: count / total_transactions 
            for item, count in item_counts.items()
        }
        
        # Run Apriori algorithm
        apriori = AprioriAlgorithm(transactions, self.min_support, self.min_confidence)
        frequent_itemsets, self.support_data = apriori.run_apriori()
        self.rules = apriori.generate_association_rules()
        
    def get_recommendations(self, cart_items, max_recommendations=5):
        """Get product recommendations based on current cart items"""
        if not cart_items or not self.rules:
            return self._get_popular_items(max_recommendations)
        
        cart_set = set(cart_items)
        recommendations = defaultdict(float)
        
        # Find rules where cart items are antecedents
        for antecedent, consequent, confidence in self.rules:
            antecedent_set = set(antecedent)
            consequent_set = set(consequent)
            
            # Check if all antecedent items are in cart
            if antecedent_set.issubset(cart_set):
                # Add consequent items not already in cart
                for item in consequent_set:
                    if item not in cart_set:
                        # Weight by confidence and support
                        support = self.support_data.get(antecedent.union(consequent), 0)
                        score = confidence * 0.7 + support * 0.3
                        recommendations[item] = max(recommendations[item], score)
        
        # Sort by score and return top recommendations
        sorted_recs = sorted(recommendations.items(), key=lambda x: x[1], reverse=True)
        
        # If we don't have enough recommendations, fill with popular items
        result = [item for item, score in sorted_recs[:max_recommendations]]
        if len(result) < max_recommendations:
            popular_items = self._get_popular_items(max_recommendations - len(result), exclude=cart_set.union(set(result)))
            result.extend(popular_items)
        
        return result[:max_recommendations]
    
    def get_frequently_bought_together(self, product_id, max_items=3):
        """Get items frequently bought together with a specific product"""
        if not self.rules:
            return []
        
        together_items = defaultdict(float)
        
        for antecedent, consequent, confidence in self.rules:
            antecedent_set = set(antecedent)
            consequent_set = set(consequent)
            
            # If product is in antecedent, add consequent items
            if product_id in antecedent_set:
                for item in consequent_set:
                    if item != product_id:
                        support = self.support_data.get(antecedent.union(consequent), 0)
                        together_items[item] += confidence * support
            
            # If product is in consequent, add antecedent items
            if product_id in consequent_set:
                for item in antecedent_set:
                    if item != product_id:
                        support = self.support_data.get(antecedent.union(consequent), 0)
                        together_items[item] += confidence * support
        
        # Sort by score and return top items
        sorted_items = sorted(together_items.items(), key=lambda x: x[1], reverse=True)
        return [item for item, score in sorted_items[:max_items]]
    
    def _get_popular_items(self, count, exclude=None):
        """Get most popular items, excluding specified items"""
        if exclude is None:
            exclude = set()
        
        popular = [
            item for item, popularity in 
            sorted(self.item_popularity.items(), key=lambda x: x[1], reverse=True)
            if item not in exclude
        ]
        return popular[:count]
    
    def get_recommendation_explanation(self, cart_items, recommended_item):
        """Get explanation for why an item was recommended"""
        if not cart_items or not self.rules:
            popularity = self.item_popularity.get(recommended_item, 0)
            return f"Popular item (bought in {popularity:.1%} of transactions)"
        
        cart_set = set(cart_items)
        best_rule = None
        best_confidence = 0
        
        for antecedent, consequent, confidence in self.rules:
            antecedent_set = set(antecedent)
            consequent_set = set(consequent)
            
            if (antecedent_set.issubset(cart_set) and 
                recommended_item in consequent_set and 
                confidence > best_confidence):
                best_rule = (antecedent, consequent, confidence)
                best_confidence = confidence
        
        if best_rule:
            antecedent, consequent, confidence = best_rule
            antecedent_items = ", ".join(sorted(antecedent))
            return f"Customers who bought {antecedent_items} also bought this ({confidence:.1%} confidence)"
        
        return "Recommended based on general popularity"