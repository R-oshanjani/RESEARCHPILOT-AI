import logging
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        error_payload = {
            "success": False,
            "status_code": response.status_code,
            "error": {
                "detail": response.data,
            },
        }
        if isinstance(response.data, dict) and "detail" in response.data:
            error_payload["error"]["message"] = str(response.data["detail"])
        else:
            error_payload["error"]["message"] = "Request validation or execution failed."
        response.data = error_payload
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return Response(
        {
            "success": False,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "error": {
                "message": "An unexpected internal server error occurred.",
                "detail": str(exc) if logger.isEnabledFor(logging.DEBUG) else "Internal error",
            },
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
