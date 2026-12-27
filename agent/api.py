
import hashlib
import asyncio
import os
import httpx
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .food_agent import (
    create_twiggy_agent,
    process_chat_message
)

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

app = FastAPI(
    title="Twiggy Genie Agent API",
    description="AI-powered food ordering assistant",
    version="1.0.0"
)

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[str] = []


# Temporary in-memory sessions.
sessions = {}
BACKEND_URL = os.getenv(
    "BACKEND_API_URL",
    "http://127.0.0.1:8000"
)


async def get_user_profile(user_token: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            f"{BACKEND_URL}/api/me",
            headers={
                "Authorization": f"Bearer {user_token}"
            }
        )

        response.raise_for_status()
        return response.json()

@app.get("/")
async def home():
    return {
        "message": "Twiggy Genie Agent API is running!"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    authorization: str = Header(...)
):

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header."
        )

    user_token = authorization[len("Bearer "):].strip()

    if not user_token:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is required."
        )

    # Use a hash as the session key instead of storing the raw JWT as the key.
    session_id = hashlib.sha256(
        user_token.encode()
    ).hexdigest()

    try:

        if session_id not in sessions:

            user_profile = await get_user_profile(user_token)
            agent, place_order_tool, cancel_order_tool = (
await create_twiggy_agent(user_token, user_profile)
)

            sessions[session_id] = {
                "agent": agent,
                "place_order_tool": place_order_tool,
                "cancel_order_tool": cancel_order_tool,
                "conversation": [],
                "pending_confirmation_id": None,
                "pending_expires_at": None,
                "lock": asyncio.Lock()
            }

        session = sessions[session_id]

        # Prevent simultaneous messages from modifying one conversation.
        async with session["lock"]:

            result = await process_chat_message(
                session["agent"],
                session["place_order_tool"],
                session["cancel_order_tool"],
                session,
                request.message
            )

        return ChatResponse(
            response=result["response"],
            tool_calls=result["tool_calls"]
        )

    except Exception as error:

        print("Chat API error:", str(error))

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your message."
        )
