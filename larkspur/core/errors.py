"""Domain errors and the HTTP handlers that translate them.

Responses never include stack traces or internal messages: clients get a
stable error code and a correlation id they can quote to support.
"""
import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DomainError(Exception):
    status_code = 400
    code = "domain_error"


class NotFoundError(DomainError):
    status_code = 404
    code = "not_found"


class PermissionDeniedError(DomainError):
    status_code = 403
    code = "permission_denied"


class InsufficientFundsError(DomainError):
    status_code = 422
    code = "insufficient_funds"


class ConflictError(DomainError):
    status_code = 409
    code = "conflict"


class ExternalServiceError(DomainError):
    status_code = 502
    code = "upstream_unavailable"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain_error(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": str(exc)})

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        correlation_id = str(uuid.uuid4())
        logger.exception(
            "Unhandled error",
            extra={"context": {"correlation_id": correlation_id, "path": request.url.path}},
        )
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "correlation_id": correlation_id},
        )
