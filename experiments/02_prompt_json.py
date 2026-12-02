from google import genai
from dotenv import load_dotenv
from google.genai import types
from pathlib import Path
import os
import json
import time

PROMPT = """I need you to look at this image, tell me what the image is, the category it belongs to, its attributes and a small caption about
        You should as well give the confidence of your claim. Your response should be in json format like
        {
            "subject": "",
            "category": "",
            "attributes": ["", ""], 
            "caption": "",
            "confidence": 0.0
        }

        Rules:
        - subject: the main thing in the image, as a lowercase, singular common name
        Be as specific as you can be sure of (e.g. "red fox", "gray wolf", "shiba inu")
        If you are unsure of the exact species, use the general name (e.g. "fox", "deer")
        - category: exactly one of "animal", "food", "landscape", "vehicle", "other"
        - attributes: 3 to 6 short, lowercase visual features, as a list of strings
        - caption: one sentence, at most 20 words
        - confidence: a number from 0.0 to 1.0 for how sure you are that the subject is correct
        """

REQUIRED = {"subject", "category", "attributes", "caption", "confidence"}

image_dir = Path("experiments/images")
results_file = Path("experiments/results/02_prompt_json.jsonl")


def remove_wrappers(response):
    """Remove wrapping backticks around json from model reponse

    If no valid '{'...'}' span exists, the response is returned unchanged,
    so json.loads fails loudly instead of the failure being hidden.

    Example: '```json{"A": 1}```' becomes 
    '{"A": 1}'
    """
    braces_start_index = response.find("{")
    if braces_start_index == -1:
        return response

    braces_end_index = response.rfind("}")
    if braces_end_index == -1:
        return response

    if braces_end_index < braces_start_index:
        return response

    return response[braces_start_index:braces_end_index+1]


def self_check():
    """Check remove_wrappers on known inputs before spending any API quota."""
    assert remove_wrappers('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert remove_wrappers('{"a": 1}') == '{"a": 1}'
    assert remove_wrappers('```\n{"a": 1}\n```') == '{"a": 1}'
    assert remove_wrappers('  \n```json\n{"a": 1}\n```\n  ') == '{"a": 1}'
    assert remove_wrappers('Here is the JSON:\n```json\n{"a": 1}\n```') == '{"a": 1}'
    assert remove_wrappers("I can't do that") == "I can't do that"
    assert remove_wrappers("} oops {") == "} oops {"
    print("self_check: remove_wrappers passed all checks\n")


def main():
    self_check()

    load_dotenv()
    client = genai.Client()
    model = os.environ["VISION_MODEL"]

    results_file.parent.mkdir(parents=True, exist_ok=True)
    with results_file.open("w") as results:
        for img in sorted(image_dir.glob("*.jpg")):
            image_bytes = img.read_bytes()
            for i in range(3):
                response = client.models.generate_content(
                    model=model,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                        PROMPT
                    ],
                )
                time.sleep(6)

                results.write(json.dumps({
                    "image": img.name,
                    "run": i,
                    "raw": response.text,
                }) + "\n")

                processed_response = remove_wrappers(response.text)
                try:
                    data_dict = json.loads(processed_response)
                except json.JSONDecodeError:
                    print(f"Invalid Json for image {img.name}, run {i}")
                    print(f"  raw: {response.text[:200]}")
                    continue

                missing_data = [field for field in REQUIRED if field not in data_dict.keys()]
                extra_data = [field for field in data_dict.keys() if field not in REQUIRED]
                print(f"{img.name} run {i}: subject={data_dict.get('subject')!r} "
                        f"category={data_dict.get('category')!r} "
                        f"confidence={data_dict.get('confidence')!r} "
                        f"missing={missing_data or 'none'} extra={extra_data or 'none'}")


if __name__ == "__main__":
    main()