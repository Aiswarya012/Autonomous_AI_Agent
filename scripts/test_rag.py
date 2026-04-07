import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services.rag_service import rag_service


TEST_QUERIES = [
    "ERROR [nginx] upstream timed out while connecting to backend server",
    "CRITICAL Out of memory: Kill process java score 900",
    "ERROR SSL handshake failed certificate expired",
    "WARNING disk SMART error bad sectors detected",
]


def main() -> None:
    print("Building FAISS index from knowledge base...\n")
    rag_service.build_index()
    print(f"Index ready | Total vectors: {rag_service._index.ntotal}\n")
    print("=" * 70)

    for query in TEST_QUERIES:
        print(f"\nQUERY: {query}")
        print("-" * 70)

        results = rag_service.retrieve(query, top_k=2)
        for i, result in enumerate(results, 1):
            print(f"\n  Match {i} (score: {result['similarity_score']}):")
            print(f"  ID:         {result['id']}")
            print(f"  Log:        {result['log'][:80]}...")
            print(f"  Root Cause: {result['root_cause']}")
            print(f"  Severity:   {result['severity']}")
            print(f"  Fix:        {result['fix'][:80]}...")

        print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
