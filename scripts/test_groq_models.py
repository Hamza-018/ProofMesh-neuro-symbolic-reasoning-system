import asyncio
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv("d:/A/proofmesh/backend/.env")

api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")

client = AsyncOpenAI(api_key=api_key, base_url=base_url)

async def check():
    try:
        models = await client.models.list()
        print("AVAILABLE GROQ MODELS:")
        for m in models.data:
            print(" -", m.id)
    except Exception as e:
        print("ERROR:", e)

asyncio.run(check())
