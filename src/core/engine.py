from collections import defaultdict, deque


class KnowledgeSystem:
    def __init__(self):
        self.facts = []
        self.parent = {}
        self.rank = {}

        self.graph = defaultdict(set)

        self.last_conflict = []

    # ---------- UNION FIND ----------
    def find(self, x):
        if x not in self.parent:
            self.parent[x] = x
            self.rank[x] = 0
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return ra

        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra

        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1

        return ra

    # ---------- ADD FACT ----------
    def add_fact(self, fact: str) -> bool:
        left, op, right = self._parse(fact)

        # simulação segura (não corrompe estado)
        snapshot = self._snapshot()

        if op == "=":
            if not self._add_equality(left, right):
                self._restore(snapshot)
                return False

        else:
            if not self._add_relation(left, right):
                self._restore(snapshot)
                return False

        self.facts.append(self._normalize(left, op, right))
        self.last_conflict = []
        return True

    # ---------- REMOVE FACT ----------
    def remove_fact(self, fact: str) -> bool:
        fact = self._normalize(*self._parse(fact))

        if fact not in self.facts:
            return False

        self.facts.remove(fact)
        self._rebuild()
        return True

    # ---------- QUERY ----------
    def query_relation(self, a: str, b: str):
        if a not in self.parent or b not in self.parent:
            return None

        ra, rb = self.find(a), self.find(b)

        if ra == rb:
            return "="

        if self._reachable(ra, rb):
            return ">"
        if self._reachable(rb, ra):
            return "<"

        return None

    # ---------- EXPLAIN ----------
    def explain_conflict(self):
        return self.last_conflict

    # ---------- INTERNAL ----------
    def _add_relation(self, a, b):
        ra, rb = self.find(a), self.find(b)

        if ra == rb:
            self.last_conflict = [f"{a} > {b}"]
            return False

        if self._reachable(rb, ra):
            path = self._find_path(rb, ra)
            self.last_conflict = path + [f"{a} > {b}"]
            return False

        self.graph[ra].add(rb)
        return True

    def _add_equality(self, a, b):
        ra, rb = self.find(a), self.find(b)

        if ra == rb:
            return True

        if self._reachable(ra, rb) or self._reachable(rb, ra):
            path = self._find_path(ra, rb) or self._find_path(rb, ra)
            self.last_conflict = path + [f"{a} = {b}"]
            return False

        new_root = self.union(ra, rb)
        old_root = rb if new_root == ra else ra

        self._merge_graph(old_root, new_root)
        return True

    def _merge_graph(self, old_root, new_root):
        for v in self.graph[old_root]:
            self.graph[new_root].add(v)

        for k in list(self.graph):
            if old_root in self.graph[k]:
                self.graph[k].remove(old_root)
                self.graph[k].add(new_root)

        if old_root in self.graph:
            del self.graph[old_root]

    def _reachable(self, start, target):
        visited = set()
        stack = [start]

        while stack:
            node = stack.pop()
            if node == target:
                return True
            if node in visited:
                continue
            visited.add(node)
            stack.extend(self.graph[node])

        return False

    def _find_path(self, start, target):
        queue = deque([(start, [start])])
        visited = set()

        while queue:
            node, path = queue.popleft()
            if node == target:
                return [f"{path[i]} > {path[i+1]}" for i in range(len(path)-1)]

            if node in visited:
                continue
            visited.add(node)

            for nxt in self.graph[node]:
                queue.append((nxt, path + [nxt]))

        return []

    def _parse(self, fact):
        fact = fact.strip()

        if ">" in fact:
            a, b = fact.split(">")
            return a.strip(), ">", b.strip()
        if "<" in fact:
            a, b = fact.split("<")
            return b.strip(), ">", a.strip()
        if "=" in fact:
            a, b = fact.split("=")
            return a.strip(), "=", b.strip()

        raise ValueError("Invalid format")

    def _normalize(self, a, op, b):
        if op == ">":
            return f"{a} > {b}"
        if op == "=":
            # Ensure canonical representation for equality facts to prevent logical-mathematical failures.
            # This ensures 'A = B' and 'B = A' are treated as the same fact.
            if a > b:
                a, b = b, a
            return f"{a} = {b}"

    def _snapshot(self):
        return (
            dict(self.parent),
            dict(self.rank),
            {k: set(v) for k, v in self.graph.items()},
            list(self.facts),
        )

    def _restore(self, snapshot):
        self.parent, self.rank, graph, self.facts = snapshot
        self.graph = defaultdict(set, graph)

    def _rebuild(self):
        old_facts = list(self.facts)

        self.parent.clear()
        self.rank.clear()
        self.graph.clear()
        self.facts = []

        for fact in old_facts:
            self.add_fact(fact)
# Neural Sig: 1776041840