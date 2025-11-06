import asyncio
from contextlib import asynccontextmanager
import random
from fastapi import FastAPI, WebSocket
from fastapi.responses import JSONResponse
from groq import Groq
from openai import OpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# client = OpenAI(api_key=OPENAI_API_KEY)
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
app = FastAPI(title="AI Sports Agent", version="0.1")

matches = []

def init_match():
    """Initialize a random match."""
    teams = ["Real Madrid", "Barcelona", "Arsenal", "Man City", "PSG", "Milan", "Inter", "Napoli", "Chelsea", "Bayern"]
    t1, t2 = random.sample(teams, 2)
    return {
        "home_team": t1,
        "away_team": t2,
        "score_home": 0,
        "score_away": 0,
        "minute": 0,
        "status": "LIVE"
    }

async def update_matches_with_llm():
    global matches
    if not matches:
        matches = [init_match() for _ in range(3)]

    prompt = f"""
    You are a live football match simulator.
    Advance each match by 3-5 minutes.
    Sometimes add goals, red cards, or other events.
    Return valid JSON with same structure, e.g.:
    [
      {{
        "home_team": "...", "away_team": "...",
        "score_home": 1, "score_away": 0,
        "minute": 45, "status": "LIVE", "last_event": "Goal by Team A"
      }}
    ]
    Current matches:
    {json.dumps(matches)}
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        matches = json.loads(response.choices[0].message.content)
        print("Updated matches from LLM")
    except Exception as e:
        print("LLM update failed:", e)

async def background_updater():
    """Continuously refresh matches."""
    while True:
        await update_matches_with_llm()
        await asyncio.sleep(8)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting AI Sports Agent (lifespan mode)...")
    updater_task = asyncio.create_task(background_updater())
    yield
    updater_task.cancel()
    print("Shutting down gracefully...")

app = FastAPI(title="AI Sports Agent (Live)", version="0.4", lifespan=lifespan)

@app.get("/matches")
async def get_matches():
    return JSONResponse(content=matches)

@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected to live stream")
    try:
        while True:
            await websocket.send_json(matches)
            await asyncio.sleep(5)
    except Exception as e:
        print("WebSocket connection closed:", e)