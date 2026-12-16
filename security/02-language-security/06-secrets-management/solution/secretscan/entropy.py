import math
from collections import Counter


def shannon_entropy(text):
    if not text:
        return 0.0
    total = len(text)
    return -sum((n / total) * math.log2(n / total) for n in Counter(text).values())
