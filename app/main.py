import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent import sql_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Custom SQL Agent",
    description="LangGraph-powered natural language SQL agent",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class QueryResponse(BaseModel):
    answer: str


@app.get("/")
def root():
    return {"message": "Custom SQL Agent API is running"}


@app.post("/query", response_model=QueryResponse)
def query_database(request: QueryRequest):
    try:
        return {"answer": sql_agent(request.question)}
    except Exception:
        logger.exception("Query failed")
        raise HTTPException(
            status_code=502,
            detail="The agent could not answer. Check the server log.",
        )
