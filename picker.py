from typing import Set, Tuple
from classifier import classify, rank_key

def pick_best(email_set: Set[str]) -> Tuple[str, str]:
    if not email_set:
        return "", ""
    ranked = sorted(email_set, key=rank_key)
    best = ranked[0]
    return best, classify(best)
