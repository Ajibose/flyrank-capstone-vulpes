from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()
model = os.environ["VISION_MODEL"]

response = client.models.generate_content(
    model=model,
    contents="Say hello in five words",
)

print(response.text)
print(response.usage_metadata)