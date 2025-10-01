from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from dotenv import load_dotenv
import os

load_dotenv()

project_endpoint = os.getenv("AZURE_PROJECT_ENDPOINT")
agent_id = os.getenv("AZURE_AGENT_ID")
project = AIProjectClient(project_endpoint, DefaultAzureCredential())


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
async def chat_endpoint(body: ChatRequest):
    try:

        thread = project.agents.threads.create()
        project.agents.messages.create(
            thread_id=thread.id,
            role="user",
            content=[{"type": "text", "text": body.message}]
        )

        run = project.agents.runs.create(
            thread_id=thread.id,
            agent_id=agent_id
        )

        while run.status in ["queued", "in_progress"]:
            await asyncio.sleep(1)
            run = project.agents.runs.get(thread.id, run.id)

        messages = project.agents.messages.list(thread.id, order="asc")
        response_text = ""
        for m in messages:
            if m.role == "assistant":
                for c in m.content:
                    if c.type == "text":
                        response_text += c.text.value 
        
        #raise Exception("Error simulado para pruebas")
        return {"reply": response_text}

    except Exception as e:
        print("Error en /api/chat:", e)
        raise HTTPException(status_code=500, detail=str(e))
