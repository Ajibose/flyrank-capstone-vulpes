from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pathlib import Path
import os
import json
import time

PROMPT = """I need you to look at this image, identify the main subject and describe it"""

image_dir = Path("experiments/images")
results_file = Path("experiments/results/03b_schema_json.jsonl")

class ImageData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(
        description=(
            "The main thing in the image, as a lowercase, singular common name. "
            "Be as specific as you can be sure of (e.g. 'red fox', 'gray wolf', 'shiba inu'). "
            "If you are unsure of the exact species, use the general name (e.g. 'fox', 'deer')."
        )
    )
    category: Literal["animal", "food", "landscape", "vehicle", "other"] = Field(
        description='exactly one of "animal", "food", "landscape", "vehicle", "other"'
    )
    attributes: list[str] = Field(min_length=3, max_length=6, description="3 to 6 short, lowercase visual features, as a list of strings")
    caption: str = Field(description="one sentence, at most 20 words")
    subject_visibility: Literal["clear", "partial", "poor"] = Field(
        description=(
            "How clearly the MAIN SUBJECT can be seen (ignore the background blur). "
            "'clear': fully visible and easy to identify. "
            "'partial': partly hidden, cut off, or small, but still identifiable. "
            "'poor': obscured by fog, darkness, blur, or distance, so it is hard to identify."
        )
    )
    confidence: float = Field(ge=0.0, le=1.0, description="How sure you are that the subject is correct, from 0.0 to 1.0")

def self_check():
    good = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail", "grass"], "caption": "A red fox sits in grass.", "confidence": 0.9, "subject_visibility": "clear"}'
    ImageData.model_validate_json(good)

    wrong_category = '{"subject": "red fox", "category": "Mammal", "attributes": ["orange fur", "bushy tail", "grass"], "caption": "A red fox sits in grass.", "confidence": 0.9, "subject_visibility": "clear"}'
    few_attr = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail"], "caption": "A red fox sits in grass.", "confidence": 0.9, "subject_visibility": "clear"}'
    high_confidence = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail", "grass"], "caption": "A red fox sits in grass.", "confidence": 1.5, "subject_visibility": "clear"}'
    extra_field = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail", "grass"], "caption": "A red fox sits in grass.", "confidence": 0.9, "subject_visibility": "clear", "color": "red"}'
    field_missing = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail", "grass"], "confidence": 0.9, "subject_visibility": "clear"}'
    visibility = '{"subject": "red fox", "category": "animal", "attributes": ["orange fur", "bushy tail", "grass"], "caption": "A red fox sits in grass.", "confidence": 0.9, "subject_visibility": "not visible"}'

    bad_cases = {
        "wrong category":   wrong_category,
        "too few attributes": few_attr,
        "confidence too high": high_confidence,
        "extra field": extra_field,
        "missing field": field_missing,
        "bad visibility": visibility,
    }
    for name, text in bad_cases.items():
        try:
            ImageData.model_validate_json(text)
            print(f"NOT CAUGHT: {name}")
        except ValidationError as e:
            print(f"caught: {name} - {e.errors()[0]['type']}")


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
                    config={
                        "response_mime_type": "application/json",
                        "response_json_schema": ImageData.model_json_schema(),
                    },
                )
                time.sleep(6)

                results.write(json.dumps({
                    "image": img.name,
                    "run": i,
                    "raw": response.text,
                }) + "\n")

                try:
                    tags = ImageData.model_validate_json(response.text)
                except ValidationError as e:
                    print(f"{img.name} run {i}: INVALID -> {[err['type'] for err in e.errors()]}")
                    print(f"  raw: {response.text[:200]}")
                    continue
                
                print(f"{img.name} run {i}: subject={tags.subject!r} "
                        f"category={tags.category!r} confidence={tags.confidence!r} visibility={tags.subject_visibility!r}")


if __name__ == "__main__":
    main()