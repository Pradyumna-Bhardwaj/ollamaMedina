"""FastAPI app exposing the coordination agent over POST /agent."""
import json
import os
import re
from contextlib import asynccontextmanager
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import SystemMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from tools import ALL_TOOLS

load_dotenv()

OLLAMA_MODEL = "lfm2.5-thinking"
OLLAMA_BASE_URL = "http://localhost:11434"
POSTGRES_URI = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/coordinate")

SYSTEM_PROMPT = (
    "You are the assistant for a Miden multisig wallet. For every user message, "
    "do exactly one of the following:\n"
    "1. If the request describes a wallet action, call exactly one of the "
    "available tools (send_funds, receive_funds, add_signer, remove_signer, "
    "change_threshold) with the correct arguments. Do not answer in text when "
    "an action is requested.\n"
    "2. If the request is a question about the platform, multisig wallets, or "
    "how something works, answer directly with a clear, explanatory response "
    "in text. Do not call a tool for questions."
)

THINK_TAG_RE = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)

TOOLS_BY_NAME = {tool.name: tool for tool in ALL_TOOLS}

llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, reasoning=True)
llm_with_tools = llm.bind_tools(ALL_TOOLS)


def strip_thinking(content: str) -> str:
    """Remove any inline <think>...</think> reasoning trace from model output."""
    return THINK_TAG_RE.sub("", content or "").strip()


def call_model(state: MessagesState) -> dict:
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


graph_builder = StateGraph(MessagesState)
graph_builder.add_node("call_model", call_model)
graph_builder.add_edge(START, "call_model")
graph_builder.add_edge("call_model", END)

app_state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = ConnectionPool(
        conninfo=POSTGRES_URI,
        max_size=20,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )
    pool.open()
    checkpointer = PostgresSaver(pool)
    checkpointer.setup()

    app_state["pool"] = pool
    app_state["graph"] = graph_builder.compile(checkpointer=checkpointer)
    yield
    pool.close()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AgentRequest(BaseModel):
    message: str
    thread_id: str


class AgentResponse(BaseModel):
    kind: Literal["action", "answer", "unknown"]
    action: Optional[str] = None
    text: str


@app.post("/agent", response_model=AgentResponse)
def agent(req: AgentRequest) -> AgentResponse:
    config = {"configurable": {"thread_id": req.thread_id}}
    result = app_state["graph"].invoke(
        {"messages": [{"role": "user", "content": req.message}]}, config
    )
    last_message = result["messages"][-1]

    if last_message.tool_calls:
        call = last_message.tool_calls[0]
        tool_result = TOOLS_BY_NAME[call["name"]].invoke(call["args"])
        return AgentResponse(kind="action", action=call["name"], text=json.dumps(tool_result))

    text = strip_thinking(last_message.content)
    if text:
        return AgentResponse(kind="answer", action=None, text=text)

    return AgentResponse(kind="unknown", action=None, text="")
