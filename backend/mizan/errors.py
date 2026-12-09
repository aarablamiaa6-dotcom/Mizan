"""Structured API errors: one stable JSON shape for the frontend."""
import logging

from rest_framework.views import exception_handler

logger = logging.getLogger("mizan.errors")


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled API error", exc_info=exc)
        return response

    detail = response.data
    if isinstance(detail, dict) and set(detail.keys()) in ({"detail"}, {"error"}):
        message = str(detail.get("detail") or detail.get("error"))
        fields = {}
    elif isinstance(detail, dict):
        message = "Please correct the highlighted fields."
        fields = {key: _flatten(value) for key, value in detail.items()}
    elif isinstance(detail, list):
        message = " ".join(_flatten(detail)) or "Request failed."
        fields = {}
    else:
        message = str(detail)
        fields = {}

    response.data = {
        "error": {
            "status": response.status_code,
            "message": message,
            "fields": fields,
        }
    }
    return response


def _flatten(value):
    if isinstance(value, (list, tuple)):
        return " ".join(_flatten(item) for item in value)
    if isinstance(value, dict):
        return " ".join(f"{key}: {_flatten(item)}" for key, item in value.items())
    return str(value)
