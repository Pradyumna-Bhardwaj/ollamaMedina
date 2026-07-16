"""Verify Ollama (via langchain-ollama) and Postgres (via langgraph-checkpoint-postgres) connections."""
import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langgraph.checkpoint.postgres import PostgresSaver
import psycopg

load_dotenv()

OLLAMA_MODEL = "lfm2.5-thinking"
OLLAMA_BASE_URL = "http://localhost:11434"
POSTGRES_URI = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/coordinate")


def check_ollama() -> None:
    print("=== Checking Ollama connection ===")
    llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
    response = llm.invoke("hello")
    print(f"Model: {OLLAMA_MODEL}")
    print(f"Reply: {response.content}")
    print("Ollama OK\n")


def check_postgres_checkpointer() -> None:
    print("=== Checking Postgres checkpointer ===")
    with PostgresSaver.from_conn_string(POSTGRES_URI) as checkpointer:
        checkpointer.setup()

    with psycopg.connect(POSTGRES_URI) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name LIKE 'checkpoint%'
                ORDER BY table_name
                """
            )
            tables = [row[0] for row in cur.fetchall()]

    print(f"Checkpointer tables found: {tables}")
    assert tables, "No checkpoint tables were created"
    print("Postgres checkpointer OK\n")


if __name__ == "__main__":
    check_ollama()
    check_postgres_checkpointer()
    print("All checks passed.")
