
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


# Load environment variables from agent/.env
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

api_key = os.getenv("GOOGLE_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not api_key:
    raise ValueError("GOOGLE_API_KEY is missing from agent/.env")


# Initialize Gemini
llm = ChatGoogleGenerativeAI(
    model=model_name,
    google_api_key=api_key,
)


# Send a test message
response = llm.invoke(
    "You are Twiggy Genie, a food ordering AI assistant. "
    "Introduce yourself in two short sentences."
)

print("\nGemini Response:\n")
print(response.content)
