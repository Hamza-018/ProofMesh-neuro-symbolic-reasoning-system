import asyncio
import os
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv("d:/A/proofmesh/backend/.env")

api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")

client = AsyncOpenAI(api_key=api_key, base_url=base_url)

async def test_model(model_name):
    print(f"Testing model: {model_name}...")
    try:
        resp = await client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a logic expert. Respond with JSON only."},
                {"role": "user", "content": 'Parse premises and conclusion from: "If it rains, the grass is wet. It is raining. Therefore, the grass is wet."'}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        print(f"  [SUCCESS] {model_name} responded:\n", resp.choices[0].message.content[:200])
        return True
    except Exception as e:
        print(f"  [FAILED] {model_name}: {e}")
        return False

async def main():
    for m in ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.6-27b", "groq/compound"]:
        ok = await test_model(m)
        if ok:
            print(f"--> RECOMMENDED MODEL: {m}")
            break

asyncio.run(main())
