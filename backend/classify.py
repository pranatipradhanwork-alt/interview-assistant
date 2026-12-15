"""Decide what kind of interview question this is.

Plain words: we count how many keywords from each list appear in the
question. The type with the most hits wins. No model needed, it is instant,
and you can explain every rule. (v2 idea: ask the LLM to classify instead.)
"""
import re

KEYWORDS = {
    "dsa": [
        "array", "string", "linked list", "tree", "graph", "stack", "queue",
        "hash", "sort", "search", "binary", "complexity", "big o", "o(n",
        "recursion", "dynamic programming", "dp", "two pointer", "sliding window",
        "heap", "algorithm", "leetcode", "reverse", "palindrome", "duplicate",
        "code", "coding", "implement", "function", "program", "subarray", "matrix",
        "fibonacci", "prime", "factorial", "anagram", "pointer", "time complexity",
        "substring", "longest", "permutation", "interval",
    ],
    "sql": [
        "sql", "query", "join", "group by", "having", "select",
        "window function", "rank", "index", "primary key", "foreign key",
        "normalization", "table", "database", "subquery", "cte",
    ],
    "genai": [
        "llm", "rag", "embedding", "vector", "fine-tun", "lora", "qlora",
        "prompt", "transformer", "attention", "token", "hallucinat", "agent",
        "langchain", "faiss", "chroma", "gpt", "llama", "genai", "generative",
        "evaluation", "rouge", "guardrail", "chunk", "model", "machine learning",
        "overfit", "precision", "recall", "imbalanc", "metric", "feature",
        "regression", "classification", "leakage", "drift", "mlops",
        "vector database", "epoch", "interview assistant", "neural network",
        "project", "hdfc", "tata steel", "voyage",
    ],
    "hr": [
        "strength", "weakness", "why should", "why do you want",
        "five years", "5 years", "conflict", "team", "challenge", 
        "fail", "mistake", "tell me about a time", "about yourself",
        "salary", "relocate", "hire you", "proud", "pressure", "leader",
        "motivat", "goal", "why this company", "gap", "good fit", "this role",
        "this position", "why should", "notice period", "expect",
    ],
}


def count_hits(q: str, words: list[str]) -> int:
    # \b = "word starts here", so "dp" does not match inside "adapt".
    return sum(bool(re.search(r"\b" + re.escape(w), q)) for w in words)


def classify(question: str) -> str:
    q = question.lower()
    hits = {kind: count_hits(q, words) for kind, words in KEYWORDS.items()}
    best = max(hits, key=hits.get)
    return best if hits[best] > 0 else "general"
