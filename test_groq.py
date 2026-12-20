
from dotenv import load_dotenv
from groq import Groq
import os

load_dotenv(override=True)

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

MODEL = "openai/gpt-oss-120b"

print("Testing model:", MODEL)

try:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": "Say: AI research tool working successfully."
            }
        ],
        max_completion_tokens=200
    )

    print("\nSUCCESS!")
    print(response.choices[0].message.content)

except Exception as e:
    print("\nFAILED!")
    print(e)
