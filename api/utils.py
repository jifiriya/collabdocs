from rest_framework.response import Response
from rest_framework.views import exception_handler


def error_response(message, status_code):
    """Return a standardized JSON error payload."""
    return Response({'error': message}, status=status_code)


def custom_exception_handler(exc, context):
    """Format DRF exceptions consistently as {'error': ...}."""
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict):
        if 'detail' in response.data:
            response.data = {'error': str(response.data['detail'])}
        elif 'error' not in response.data:
            response.data = {'error': response.data}
    return response
