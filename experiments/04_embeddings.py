import json
import math
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

TEXTS = [
    "red fox", "Vulpes vulpes", "fox", "arctic fox",
    "gray wolf", "Canis lupus", "shiba inu", "dog",
    "deer", "pizza", "penguin",
]

results_file = Path("experiments/results/04a_embeddings.jsonl")

def cosine_similarity(a, b):
    magnitude_a = np.linalg.norm(a)
    magnitude_b = np.linalg.norm(b)
    if magnitude_a == 0 or magnitude_b == 0:
        raise ValueError("cannot compute cosine similarity with a zero-magnitude vector")

    dot_a_b = np.dot(a, b)

    similarity = dot_a_b / (magnitude_a * magnitude_b)

    return similarity


def self_check():
    known_cases = [
        ([1, 0], [1, 0], 1.0),
        ([1, 0], [0, 1], 0.0),
        ([1, 0], [-1, 0], -1.0),
        ([1, 1], [2, 2], 1.0), 
    ]
    for a, b, expected in known_cases:
        got = cosine_similarity(a, b)
        status = "pass" if math.isclose(got, expected, abs_tol=1e-9) else "FAIL"
        print(f"{status}: cosine({a}, {b}) = {got:.4f}, expected {expected}")

    # Cases that MUST raise an error
    error_cases = {
        "zero vector": ([0, 0], [1, 0]),
        "empty vector": ([], [1, 0]),
    }
    for name, (a, b) in error_cases.items():
        try:
            cosine_similarity(a, b)
            print(f"NOT CAUGHT: {name}")
        except ValueError:
            print(f"caught: {name}")

def main():
    self_check()

    load_dotenv()
    client = genai.Client()

    results_file.parent.mkdir(parents=True, exist_ok=True)

    with results_file.open("w") as results:
        response = client.models.embed_content(
            model=os.environ["EMBEDDING_MODEL"],
            contents=TEXTS,
            config=types.EmbedContentConfig(
                task_type="SEMANTIC_SIMILARITY",
                output_dimensionality=768,
            )
        )

        vectors = [e.values for e in response.embeddings]

        assert len(vectors) == len(TEXTS), f"expected {len(TEXTS)} vectors, got {len(vectors)}"
        assert all(len(v) == 768 for v in vectors), "every vector must have 768 dimensions"

        pivot = vectors[0]
        pairs = []
        for label, vector in zip(TEXTS[1:], vectors[1:]):
            score = cosine_similarity(pivot, vector)
            pairs.append((label, score))

        ranked = sorted(pairs, key=lambda p: p[1], reverse=True)

        for label, score in ranked:
            print(f"{score:.3f}  red fox  vs  {label}")

        for pair in ranked:
            results.write(json.dumps({
                "pivot": "red fox",
                "label": pair[0],
                "score": float(pair[1]),
            }) + "\n")


if __name__ == "__main__":
    main()