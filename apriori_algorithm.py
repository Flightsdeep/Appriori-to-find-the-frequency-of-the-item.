import pandas as pd
from collections import defaultdict
from itertools import combinations

class AprioriAlgorithm:
    def __init__(self, transactions, min_support=0.1, min_confidence=0.5):
        self.transactions = transactions
        self.min_support = min_support
        self.min_confidence = min_confidence
        self.num_transactions = len(transactions)
        self.frequent_itemsets = {}
        self.support_data = {}

    def create_c1(self):
        """Create first candidate set of single items"""
        c1 = set()
        for transaction in self.transactions:
            for item in transaction:
                c1.add(frozenset([item]))
        return c1

    def generate_support_data(self, itemset):
        """Calculate support for an itemset"""
        count = 0
        for transaction in self.transactions:
            if itemset.issubset(transaction):
                count += 1
        return count / self.num_transactions

    def generate_frequent_itemsets(self, candidates):
        """Generate frequent itemsets that meet minimum support threshold"""
        frequent = set()
        for itemset in candidates:
            support = self.generate_support_data(itemset)
            if support >= self.min_support:
                frequent.add(itemset)
                self.support_data[itemset] = support
        return frequent

    def apriori_gen(self, frequent_itemsets, k):
        """Generate candidate itemsets of size k+1 from frequent itemsets of size k"""
        candidates = set()
        for f1 in frequent_itemsets:
            for f2 in frequent_itemsets:
                if len(f1.union(f2)) == k:
                    candidates.add(f1.union(f2))
        return candidates

    def run_apriori(self):
        """Main method to run the Apriori algorithm"""
        C1 = self.create_c1()
        L1 = self.generate_frequent_itemsets(C1)
        current_L = L1
        k = 2

        while current_L:
            self.frequent_itemsets[k-1] = current_L
            candidates = self.apriori_gen(current_L, k)
            current_L = self.generate_frequent_itemsets(candidates)
            k += 1

        return self.frequent_itemsets, self.support_data

    def generate_association_rules(self):
        """Generate association rules with confidence above minimum threshold"""
        rules = []
        for k, frequent_sets in self.frequent_itemsets.items():
            if k < 2:  # Skip single items
                continue
            for itemset in frequent_sets:
                for i in range(1, len(itemset)):
                    for antecedent in combinations(itemset, i):
                        antecedent = frozenset(antecedent)
                        consequent = itemset - antecedent
                        confidence = (
                            self.support_data[itemset] / 
                            self.support_data[antecedent]
                        )
                        if confidence >= self.min_confidence:
                            rules.append((antecedent, consequent, confidence))
        return rules

def load_transactions(filename):
    """Load transactions from a CSV file"""
    df = pd.read_csv(filename)
    # Convert transactions to list of sets
    transactions = df.values.tolist()
    # Remove any NaN values and convert to sets
    transactions = [set(filter(lambda x: pd.notna(x), transaction)) for transaction in transactions]
    return transactions

def main():
    # Get input from user
    filename = "grocery_transactions.csv"
    min_support = float(input("Enter minimum support threshold (0-1): "))
    min_confidence = float(input("Enter minimum confidence threshold (0-1): "))

    # Load transactions
    transactions = load_transactions(filename)

    # Initialize and run Apriori algorithm
    apriori = AprioriAlgorithm(transactions, min_support, min_confidence)
    frequent_itemsets, support_data = apriori.run_apriori()

    # Display frequent itemsets
    print("\nFrequent Itemsets:")
    for k, itemsets in frequent_itemsets.items():
        print(f"\n{k}-itemsets:")
        for itemset in itemsets:
            support = support_data[itemset]
            print(f"Items: {set(itemset)}, Support: {support:.3f}")

    # Generate and display association rules
    print("\nAssociation Rules:")
    rules = apriori.generate_association_rules()
    for antecedent, consequent, confidence in rules:
        support = support_data[antecedent.union(consequent)]
        print(f"{set(antecedent)} -> {set(consequent)}")
        print(f"Confidence: {confidence:.3f}")
        print(f"Support: {support:.3f}\n")

if __name__ == "__main__":
    main()