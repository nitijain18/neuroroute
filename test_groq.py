import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
key = os.getenv("GROQ_API_KEY")
print("Key loaded:", bool(key), "| starts with:", (key or "")[:4])

client = Groq(api_key=key)
r = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[{"role": "user", "content": "Say hi"}],
)
print(r.choices[0].message.content)