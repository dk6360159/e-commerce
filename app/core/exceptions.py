from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError


@dataclass(frozen=True)
class AppFailure:
    code: str
    message: str
    status_code: int = status.HTTP_400_BAD_REQUEST
    details: dict[str, Any] | list[Any] | None = None


class AppException(Exception):
    def __init__(self, failure: AppFailure) -> None:
        self.failure = failure
        super().__init__(failure.message)


class Failures:
    @staticmethod
    def bad_request(message: str, code: str = "bad_request", details: Any = None) -> AppException:
        return AppException(AppFailure(code=code, message=message, details=details))

    @staticmethod
    def unauthorized(message: str = "Authentication required", code: str = "unauthorized") -> AppException:
        return AppException(AppFailure(code=code, message=message, status_code=status.HTTP_401_UNAUTHORIZED))

    @staticmethod
    def forbidden(message: str = "You do not have permission", code: str = "forbidden") -> AppException:
        return AppException(AppFailure(code=code, message=message, status_code=status.HTTP_403_FORBIDDEN))

    @staticmethod
    def not_found(resource: str = "Resource", code: str = "not_found") -> AppException:
        return AppException(
            AppFailure(code=code, message=f"{resource} not found", status_code=status.HTTP_404_NOT_FOUND)
        )

    @staticmethod
    def conflict(message: str, code: str = "conflict") -> AppException:
        return AppException(AppFailure(code=code, message=message, status_code=status.HTTP_409_CONFLICT))

    @staticmethod
    def validation(message: str, details: Any = None, code: str = "validation_error") -> AppException:
        return AppException(
            AppFailure(code=code, message=message, status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, details=details)
        )


def _payload(failure: AppFailure, request: Request) -> dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": failure.code,
            "message": failure.message,
            "details": failure.details,
        },
        "path": request.url.path,
    }


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(status_code=exc.failure.status_code, content=_payload(exc.failure, request))


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    failure = AppFailure(
        code="request_validation_error",
        message="Invalid request payload",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details=exc.errors(),
    )
    return JSONResponse(status_code=failure.status_code, content=_payload(failure, request))


async def integrity_exception_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    failure = AppFailure(
        code="integrity_error",
        message="Request violates a database constraint",
        status_code=status.HTTP_409_CONFLICT,
    )
    return JSONResponse(status_code=failure.status_code, content=_payload(failure, request))


async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    failure = AppFailure(
        code="database_error",
        message="Database operation failed",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
    return JSONResponse(status_code=failure.status_code, content=_payload(failure, request))


def install_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_exception_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_exception_handler)
