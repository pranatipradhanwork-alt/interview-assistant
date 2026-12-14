"""Run this after you change anything in data/:  python backend/ingest.py"""
from rag import build_index

if __name__ == "__main__":
    n = build_index()
    print(f"Indexed {n} chunks from data/ into backend/index/")
