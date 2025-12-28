import json
import os
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class UserSessionManager:
    def __init__(self, sessions_file="user_sessions.json"):
        self.sessions_file = sessions_file
        self.sessions = {}
        self.load_sessions()
    
    def load_sessions(self):
        """Load user sessions from JSON file"""
        if os.path.exists(self.sessions_file):
            try:
                with open(self.sessions_file, 'r') as f:
                    data = json.load(f)
                    self.sessions = data.get('sessions', {})
            except (json.JSONDecodeError, KeyError):
                self.sessions = {}
    
    def save_sessions(self):
        """Save user sessions to JSON file"""
        # Clean up old sessions before saving
        self._cleanup_old_sessions()
        
        data = {'sessions': self.sessions}
        with open(self.sessions_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def create_session(self, user_id: Optional[str] = None) -> str:
        """Create a new user session"""
        session_id = str(uuid.uuid4())
        
        self.sessions[session_id] = {
            'session_id': session_id,
            'user_id': user_id,
            'created_at': datetime.now().isoformat(),
            'last_activity': datetime.now().isoformat(),
            'cart_items': [],
            'viewed_products': [],
            'purchase_history': [],
            'recommendations_shown': [],
            'recommendations_clicked': []
        }
        
        self.save_sessions()
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session by ID"""
        session = self.sessions.get(session_id)
        if session:
            # Update last activity
            session['last_activity'] = datetime.now().isoformat()
            self.save_sessions()
        return session
    
    def add_to_cart(self, session_id: str, product_id: str) -> bool:
        """Add product to user's cart"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        if product_id not in session['cart_items']:
            session['cart_items'].append(product_id)
            self.save_sessions()
        return True
    
    def remove_from_cart(self, session_id: str, product_id: str) -> bool:
        """Remove product from user's cart"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        if product_id in session['cart_items']:
            session['cart_items'].remove(product_id)
            self.save_sessions()
        return True
    
    def clear_cart(self, session_id: str) -> bool:
        """Clear user's cart"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session['cart_items'] = []
        self.save_sessions()
        return True
    
    def add_viewed_product(self, session_id: str, product_id: str) -> bool:
        """Track that user viewed a product"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        # Add to beginning of list (most recent first)
        if product_id in session['viewed_products']:
            session['viewed_products'].remove(product_id)
        
        session['viewed_products'].insert(0, product_id)
        
        # Keep only last 50 viewed products
        session['viewed_products'] = session['viewed_products'][:50]
        self.save_sessions()
        return True
    
    def record_purchase(self, session_id: str, product_ids: List[str]) -> bool:
        """Record a purchase transaction"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        purchase = {
            'timestamp': datetime.now().isoformat(),
            'products': product_ids
        }
        
        session['purchase_history'].append(purchase)
        # Clear cart after purchase
        session['cart_items'] = []
        self.save_sessions()
        return True
    
    def track_recommendation_shown(self, session_id: str, product_id: str, context: str) -> bool:
        """Track that a recommendation was shown to user"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        recommendation = {
            'timestamp': datetime.now().isoformat(),
            'product_id': product_id,
            'context': context  # e.g., 'cart_recommendations', 'product_page'
        }
        
        session['recommendations_shown'].append(recommendation)
        self.save_sessions()
        return True
    
    def track_recommendation_clicked(self, session_id: str, product_id: str, context: str) -> bool:
        """Track that user clicked on a recommendation"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        click = {
            'timestamp': datetime.now().isoformat(),
            'product_id': product_id,
            'context': context
        }
        
        session['recommendations_clicked'].append(click)
        self.save_sessions()
        return True
    
    def get_user_transactions(self, session_id: str) -> List[List[str]]:
        """Get user's purchase history as transactions for training"""
        session = self.get_session(session_id)
        if not session:
            return []
        
        transactions = []
        for purchase in session['purchase_history']:
            transactions.append(purchase['products'])
        
        return transactions
    
    def get_all_transactions(self) -> List[List[str]]:
        """Get all purchase transactions from all sessions"""
        transactions = []
        for session in self.sessions.values():
            for purchase in session.get('purchase_history', []):
                transactions.append(purchase['products'])
        
        return transactions
    
    def _cleanup_old_sessions(self, days_old: int = 30):
        """Remove sessions older than specified days"""
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        sessions_to_remove = []
        for session_id, session in self.sessions.items():
            try:
                last_activity = datetime.fromisoformat(session['last_activity'])
                if last_activity < cutoff_date:
                    sessions_to_remove.append(session_id)
            except (ValueError, KeyError):
                # Invalid date format, remove session
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            del self.sessions[session_id]
    
    def get_recommendation_stats(self, session_id: str) -> Dict:
        """Get recommendation performance stats for a session"""
        session = self.get_session(session_id)
        if not session:
            return {}
        
        shown = len(session.get('recommendations_shown', []))
        clicked = len(session.get('recommendations_clicked', []))
        
        return {
            'recommendations_shown': shown,
            'recommendations_clicked': clicked,
            'click_through_rate': clicked / shown if shown > 0 else 0
        }