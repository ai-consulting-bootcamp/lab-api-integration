import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

if __name__ == "__main__":
    for name in ("OPENAI_API_KEY", "COHERE_API_KEY", "NEWS_API_KEY"):
        print(f"{name} gevonden: {bool(os.getenv(name))}")