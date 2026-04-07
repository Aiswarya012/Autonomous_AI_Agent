import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.services.llm_service import llm_service


SAMPLE_LOG = """
2024-03-15 14:23:01 ERROR [nginx] upstream timed out (110: Connection timed out)
while connecting to upstream, client: 192.168.1.50, server: api.example.com,
request: "POST /api/v1/users HTTP/1.1", upstream: "http://127.0.0.1:8080/api/v1/users",
host: "api.example.com"
"""

SYSTEM_PROMPT = (
    "You are a senior DevOps engineer. Analyze the following application log. "
    "Identify the issue, its likely root cause, and suggest a fix. "
    "Be concise and technical."
)


async def main() -> None:
    print("Checking Ollama health...")
    healthy = await llm_service.health_check()
    if not healthy:
        print("ERROR: Ollama is not running. Start it with: ollama serve")
        sys.exit(1)
    print("Ollama is healthy.\n")

    print(f"Sending sample log to {llm_service._model}...\n")
    print(f"INPUT LOG:\n{SAMPLE_LOG.strip()}\n")
    print("-" * 60)

    response = await llm_service.generate(prompt=SAMPLE_LOG.strip(), system_prompt=SYSTEM_PROMPT)

    print(f"\nLLM RESPONSE:\n{response}")


if __name__ == "__main__":
    asyncio.run(main())
