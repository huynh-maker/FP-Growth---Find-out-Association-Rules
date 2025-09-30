import pandas as pd
from collections import defaultdict, namedtuple


class FPNode:
    def __init__(self, item, count, parent):
        self.item = item
        self.count = count
        self.parent = parent
        self.children = {}
        self.link = None  # link to next node with same item

    def increment(self, count=1):
        self.count += count


class FPTree:
    def __init__(self, transactions, min_support):
        self.min_support = min_support
        self.header_table = defaultdict(int)

        # Count frequency of each item
        for t in transactions:
            for item in t:
                self.header_table[item] += 1

        # Remove infrequent items
        self.header_table = {k: v for k, v in self.header_table.items()
                             if v >= min_support}

        # Build header links
        self.headers = {item: None for item in self.header_table}

        # Build tree
        self.root = FPNode(None, 1, None)
        for t in transactions:
            filtered = [i for i in t if i in self.header_table]
            filtered.sort(key=lambda x: self.header_table[x], reverse=True)
            self.insert_tree(filtered, self.root)

    def insert_tree(self, items, node):
        if not items:
            return
        first = items[0]
        if first in node.children:
            node.children[first].increment()
        else:
            new_node = FPNode(first, 1, node)
            node.children[first] = new_node

            # Update header table
            if self.headers[first] is None:
                self.headers[first] = new_node
            else:
                current = self.headers[first]
                while current.link is not None:
                    current = current.link
                current.link = new_node

        remaining = items[1:]
        self.insert_tree(remaining, node.children[first])

    def conditional_pattern_base(self, item):
        """Return conditional pattern base for given item"""
        patterns = []
        node = self.headers[item]
        while node is not None:
            path = []
            parent = node.parent
            while parent is not None and parent.item is not None:
                path.append(parent.item)
                parent = parent.parent
            for _ in range(node.count):
                if path:
                    patterns.append(path)
            node = node.link
        return patterns


def mine_tree(tree, prefix, freq_itemsets):
    # items sorted by frequency ascending
    items = sorted(tree.header_table.items(), key=lambda x: x[1])
    for item, support in items:
        new_freqset = prefix.copy()
        new_freqset.add(item)
        freq_itemsets[frozenset(new_freqset)] = support

        # Build conditional FP-tree
        cond_patterns = tree.conditional_pattern_base(item)
        if cond_patterns:
            cond_tree = FPTree(cond_patterns, tree.min_support)
            if cond_tree.header_table:
                mine_tree(cond_tree, new_freqset, freq_itemsets)


def fpgrowth(csv_file, min_support):
    transactions = pd.read_csv(csv_file)
    transactions = [
        [item for item in row if pd.notna(item)]
        for _, row in transactions.iterrows()
    ]

    tree = FPTree(transactions, min_support)
    freq_itemsets = {}
    mine_tree(tree, set(), freq_itemsets)

    results = pd.DataFrame(
    [(tuple(itemset), support) for itemset, support in freq_itemsets.items()],
    columns=["Itemset", "Support"]
    )
# Sắp xếp giảm dần theo Support
    results = results.sort_values(by="Support", ascending=False).reset_index(drop=True)

# >>> Gom các itemset có cùng item cuối
    results["LastItem"] = results["Itemset"].apply(lambda x: x[-1] if len(x) > 0 else None)
    
    grouped = results.groupby("LastItem")[["Itemset", "Support"]].apply(
        lambda df: [f"{tuple(itemset)}:{support}" 
                    for itemset, support in zip(df["Itemset"], df["Support"])]
    ).reset_index(name="Itemsets_with_Support")


    
    print("\n=== Frequent Itemsets Grouped by Last Item ===")
    for _, row in grouped.iterrows():
        print(f"{row['LastItem']} -> {', '.join(row['Itemsets_with_Support'])}")

    return freq_itemsets


# ------------------ Example Usage ------------------
if __name__ == "__main__":
    min_support = 40000
    freq_itemsets = fpgrowth("transactions.csv", min_support)

