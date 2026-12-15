import asyncio
import os
import re
import sys
from contextlib import asynccontextmanager
from typing import TypedDict

from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from langgraph.graph import StateGraph, START, END
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import BaseModel, ConfigDict, Field

from policy import answer_policy
from guards import UNKNOWN, classify, validate
from voice import transcribe


class State(TypedDict, total=False):
    question: str
    route: str
    category: str
    answer: str


def lookup(state):
    return {"answer": answer_policy(state["question"]) or UNKNOWN}


async def ticket(state):
    category = state["category"]
    result = await app.state.session.call_tool("create_ticket", {"category": category})
    reference = result.content[0].text
    if result.isError or not re.fullmatch(r"MOCK-[A-Z]{8}", reference):
        raise ValueError()
    return {"answer": f"Mock {category} ticket created. Reference {reference}. No message was sent."}


async def balance(state):
    result = await app.state.session.call_tool("get_my_leave_balance", {})
    if result.isError:
        raise ValueError()
    days = int(result.content[0].text)
    if not 0 <= days <= 32767:
        raise ValueError()
    return {"answer": f"You have {days} days of annual leave left."}


graph = StateGraph(State)
for name, fn in [("route_query", classify), ("policy", lookup), ("mcp", balance), ("ticket", ticket), ("validate", validate)]:
    graph.add_node(name, fn)
graph.add_edge(START, "route_query")
graph.add_conditional_edges("route_query", lambda s: s["route"],
                            {"direct": "validate", "policy": "policy", "mcp": "mcp", "ticket": "ticket"})
graph.add_edge("policy", "validate")
graph.add_edge("ticket", "validate")
graph.add_edge("mcp", "validate")
graph.add_edge("validate", END)
workflow = graph.compile()


@asynccontextmanager
async def lifespan(app):
    params = StdioServerParameters(command=sys.executable, args=["leave_server.py"],
                                   env={"LEAVE_PASSWORD": os.environ["LEAVE_PASSWORD"]})
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        app.state.session = session
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse({"detail": "Enter a question of 1 to 500 characters."}, status_code=422)


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=500)


@app.get("/")
def index():
    return FileResponse("index.html")


@app.post("/ask")
async def ask(query: Query):
    try:
        result = await asyncio.wait_for(workflow.ainvoke({"question": query.text}), 25)
        return JSONResponse({"answer": result["answer"], "route": result["route"]},
                            headers={"Cache-Control": "no-store"})
    except Exception:
        raise HTTPException(503, "Helpdesk temporarily unavailable.") from None

@app.get("/capture.js")
def capture():
    return FileResponse("capture.js", media_type="text/javascript")


@app.post("/voice")
async def voice(request: Request):
    # Mono signed PCM, 16 kHz. No multipart files, temporary audio or transcripts on disk.
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415, "Expected PCM audio.")
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > 20 * 32000:
            raise HTTPException(413, "Audio too long.")
        audio.extend(chunk)
    if len(audio) < 8000 or len(audio) % 2:
        raise HTTPException(422, "Invalid recording.")
    text = await run_in_threadpool(transcribe, audio)
    if not text or len(text) > 500:
        raise HTTPException(422, "Please repeat the question.")
    return await ask(Query(text=text))
