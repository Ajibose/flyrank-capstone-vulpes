from google import genai
from dotenv import load_dotenv
from google.genai import types
from pathlib import Path
import os

load_dotenv()

client = genai.Client()
model = os.environ["VISION_MODEL"]

image_dir = Path("experiments/images")

for img in sorted(image_dir.glob("*.jpg")):
    image_bytes = img.read_bytes()

    response = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
            "What is in this image"
        ],
    )

    image_token = None

    for detail in response.usage_metadata.prompt_tokens_details:
        if detail.modality == "IMAGE":
            image_token = detail.token_count

    print(f"{img.name}: {image_token} image tokens")
    print(f"  {response.text}\n")