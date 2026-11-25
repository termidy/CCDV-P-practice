"""BM25: the keyword search from the refresher. Rare words of the question that a short chunk shares win."""
import math
import re
from collections import Counter

WORD = re.compile(r"[a-z0-9]+")


def words(text):
    return WORD.findall(text.lower())


class BM25:
    def __init__(self, chunks, k1=1.5, b=0.75):
        self.chunks = chunks
        self.docs = [Counter(words(c["text"])) for c in chunks]
        sizes = [sum(d.values()) for d in self.docs]
        self.avg = sum(sizes) / len(sizes)
        n = len(self.docs)
        df = Counter(w for d in self.docs for w in d)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5))
                    for w, f in df.items()}
        self.k1, self.b = k1, b

    def score(self, query, doc):
        size = sum(doc.values())
        norm = self.k1 * (1 - self.b + self.b * size / self.avg)
        return sum(self.idf.get(w, 0) * doc[w] * (self.k1 + 1)
                   / (doc[w] + norm) for w in set(words(query)))

    def search(self, query, k):
        ranked = sorted(zip(self.chunks, self.docs),
                        key=lambda cd: -self.score(query, cd[1]))
        return [chunk for chunk, _ in ranked[:k]]
