import os
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query keywords or natural language question")
    num_results: int = Field(5, ge=1, le=10, description="Number of search results to return, 1-10")
    freshness: Optional[str] = Field(
        None,
        description="Optional freshness filter. Supported values: day, week, month, year",
    )


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source: Optional[str] = None
    published_date: Optional[str] = None


class SearchResponse(BaseModel):
    query: str
    answer: Optional[str] = None
    results: List[SearchResult]


app = FastAPI(
    title="Coze Web Search Plugin API",
    description="A simple web search API for Coze custom plugin import. It searches the web and returns titles, URLs, snippets, sources, and optional answer text.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _check_plugin_api_key(x_api_key: Optional[str]) -> None:
    """Optional endpoint protection. Set PLUGIN_API_KEY to enable."""
    expected = os.getenv("PLUGIN_API_KEY", "").strip()
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid X-API-Key")


def _serper_tbs(freshness: Optional[str]) -> Optional[str]:
    mapping = {
        "day": "qdr:d",
        "week": "qdr:w",
        "month": "qdr:m",
        "year": "qdr:y",
    }
    return mapping.get((freshness or "").lower())


async def _search_with_serper(req: SearchRequest) -> SearchResponse:
    api_key = os.getenv("SERPER_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="SERPER_API_KEY is not configured")

    payload: Dict[str, Any] = {
        "q": req.query,
        "num": req.num_results,
        "gl": os.getenv("SERPER_GL", "cn"),
        "hl": os.getenv("SERPER_HL", "zh-cn"),
    }
    tbs = _serper_tbs(req.freshness)
    if tbs:
        payload["tbs"] = tbs

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json=payload,
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Serper search failed: {response.status_code} {response.text[:300]}",
        )

    data = response.json()
    organic = data.get("organic", []) or []
    answer_box = data.get("answerBox") or {}
    answer = answer_box.get("answer") or answer_box.get("snippet")

    results: List[SearchResult] = []
    for item in organic[: req.num_results]:
        url = item.get("link") or item.get("url") or ""
        title = item.get("title") or "Untitled"
        snippet = item.get("snippet") or ""
        source = item.get("source") or None
        date = item.get("date") or None
        if url:
            results.append(
                SearchResult(
                    title=title,
                    url=url,
                    snippet=snippet,
                    source=source,
                    published_date=date,
                )
            )

    return SearchResponse(query=req.query, answer=answer, results=results)


async def _search_with_tavily(req: SearchRequest) -> SearchResponse:
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="TAVILY_API_KEY is not configured")

    days = None
    if req.freshness == "day":
        days = 1
    elif req.freshness == "week":
        days = 7
    elif req.freshness == "month":
        days = 30
    elif req.freshness == "year":
        days = 365

    payload: Dict[str, Any] = {
        "api_key": api_key,
        "query": req.query,
        "search_depth": "basic",
        "max_results": req.num_results,
        "include_answer": True,
        "include_raw_content": False,
    }
    if days:
        payload["days"] = days

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post("https://api.tavily.com/search", json=payload)

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Tavily search failed: {response.status_code} {response.text[:300]}",
        )

    data = response.json()
    results = [
        SearchResult(
            title=item.get("title") or "Untitled",
            url=item.get("url") or "",
            snippet=item.get("content") or "",
            source=None,
            published_date=item.get("published_date") or None,
        )
        for item in (data.get("results", []) or [])
        if item.get("url")
    ]

    return SearchResponse(query=req.query, answer=data.get("answer"), results=results)


@app.get("/health", summary="Health check")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/search", response_model=SearchResponse, summary="Search the web")
async def search_web(req: SearchRequest, x_api_key: Optional[str] = Header(None)) -> SearchResponse:
    """
    Search the public web and return structured search results.

    Provider selection:
    - SEARCH_PROVIDER=serper, default and recommended for general Google-style search.
    - SEARCH_PROVIDER=tavily, recommended for AI-answer-style search.
    """
    _check_plugin_api_key(x_api_key)

    query = req.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="query cannot be empty")

    provider = os.getenv("SEARCH_PROVIDER", "serper").strip().lower()
    if provider == "tavily":
        return await _search_with_tavily(req)
    return await _search_with_serper(req)
