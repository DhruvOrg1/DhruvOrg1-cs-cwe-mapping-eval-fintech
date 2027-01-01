"""Public help-centre search page."""
import logging

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/help", tags=["help"])

ARTICLES = {
    "Block a lost card": "/help/articles/block-card",
    "Change your daily limit": "/help/articles/daily-limit",
    "Download a statement": "/help/articles/statements",
    "Dispute a card payment": "/help/articles/disputes",
}


def _result_list(text: str) -> str:
    matches = [(title, url) for title, url in ARTICLES.items() if text.lower() in title.lower()]
    return "".join(f'<li><a href="{url}">{title}</a></li>' for title, url in matches)


@router.get("/search", response_class=HTMLResponse)
def search_page(q: str = Query(default="", max_length=500)) -> HTMLResponse:
    """Show the text the visitor searched for, followed by the matching articles."""
    page = (
        "<html><head><title>Help centre</title></head><body>"
        '<form action="/v1/help/search">'
        '<input name="q" value="' + q + '"><button>Search</button></form>'
        "<h1>Results for " + q + "</h1>"
        "<ul>" + _result_list(q) + "</ul>"
        "<script>window.lastSearch = '" + q + "';</script>"
        "</body></html>"
    )
    logger.info("Help page searched", extra={"context": {"length": len(q)}})
    return HTMLResponse(content=page)
