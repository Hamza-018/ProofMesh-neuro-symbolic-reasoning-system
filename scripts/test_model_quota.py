import asyncio
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv("d:/A/proofmesh/backend/.env")

api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")

client = AsyncOpenAI(api_key=api_key, base_url=base_url)

async def check():
    for model in ["qwen/qwen3.6-27b", "allam-2-7b", "openai/gpt-oss-120b"]:
        try:
            resp = await client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )
            print(f"[OK] {model}:", resp.choices[0].message.content)
        except Exception as e:
            print(f"[FAIL] {model}:", e)

asyncio.run(check())
