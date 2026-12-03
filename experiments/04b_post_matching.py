import json
import math
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types

POSTS = {
    "red_fox": (
        "How red foxes hunt in winter. Red foxes listen for mice moving under the snow, "
        "then leap high and pounce headfirst to catch them. Their orange coats and bushy "
        "tails make them easy to spot against the white landscape."
    ),
    "vulpes_no_fox_word": (
        "Vulpes vulpes is moving into our cities. This small wild canid, with its "
        "rust-coloured coat and white-tipped tail, now raids bins and makes dens under "
        "garden sheds across Europe. Urban Vulpes vulpes are often bolder than their "
        "rural relatives."
    ),
    "wolf_pack": (
        "How wolves hunt as a pack. Gray wolves work together to track and tire out "
        "large prey such as elk, taking turns to lead the chase. A pack's success depends "
        "on communication through howls, body language and scent."
    ),
    "shiba_care": (
        "Caring for a Shiba Inu. This spirited Japanese breed has a thick double coat "
        "that sheds heavily twice a year and needs regular brushing. Shiba Inus are clever "
        "and independent, so early training and plenty of exercise keep them happy."
    ),
    "penguins_no_match": (
        "Emperor penguins survive the Antarctic winter. Thousands of them huddle together "
        "on the sea ice, rotating between the warm centre and the windy edge. The males "
        "balance a single egg on their feet for about two months without eating."
    ),
}

results_file = Path("experiments/results/04b_post_matching.jsonl")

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

def load_captions():
    captions = {}
    for line in Path("experiments/results/03b_schema_json.jsonl").open():
        record = json.loads(line)
        if record["run"] != 0:
            continue
        tags = json.loads(record["raw"])
        captions[record["image"]] = tags["caption"]

    return captions

def main():
    self_check()

    load_dotenv()
    client = genai.Client()

    results_file.parent.mkdir(parents=True, exist_ok=True)

    with results_file.open("w") as results:
        captions = load_captions()
        assert len(captions) == 7, f"expected 7 captions, got {len(captions)}"
        post_ids = list(POSTS)
        image_names = list(captions)

        texts = [POSTS[p] for p in post_ids] + [captions[i] for i in image_names]

        response = client.models.embed_content(
            model=os.environ["EMBEDDING_MODEL"],
            contents=texts,
            config=types.EmbedContentConfig(
                task_type="SEMANTIC_SIMILARITY",
                output_dimensionality=768,
            )
        )

        vectors = [e.values for e in response.embeddings]
        assert len(vectors) == len(texts), f"expected {len(texts)} vectors, got {len(vectors)}"
        assert all(len(v) == 768 for v in vectors), "every vector must have 768 dimensions"

        post_vectors = vectors[:len(post_ids)]
        caption_vectors = vectors[len(post_ids):]

        for post_id, post_vec in zip(post_ids, post_vectors):
            pairs = []
            for image_name, caption_vec in zip(image_names, caption_vectors):
                score = cosine_similarity(post_vec, caption_vec)
                pairs.append((image_name, score))

            ranked = sorted(pairs, key=lambda p: p[1], reverse=True)

            print(f"\nPOST: {post_id}")
            i = 1
            for image_name, score in ranked:
                print(f"  {score:.3f}  {image_name}")
                results.write(json.dumps({
                    "post": post_id,
                    "image": image_name,
                    "score": float(score),
                    "rank": i,
                }) + "\n")

                i += 1

if __name__ == "__main__":
    main()