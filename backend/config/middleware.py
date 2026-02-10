"""
Middleware for request tracking and structured logging.

This middleware:
- Generates unique request IDs for correlation
- Captures user information for logging context
- Tracks request/response timing
- Adds structured logging context to each request
"""

import logging
import time
import uuid
from django.utils.deprecation import MiddlewareMixin
from config.logging_config import set_logging_context, clear_logging_context

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to add request tracking and logging context.
    
    This middleware:
    1. Generates a unique request_id for each request
    2. Captures user and client information
    3. Adds context to all logs during request processing
    4. Logs request/response with timing information
    """
    
    def process_request(self, request):
        """
        Process incoming request and set up logging context.
        
        Args:
            request: Django HttpRequest object
        """
        # Generate or extract request ID
        request_id = request.META.get('HTTP_X_REQUEST_ID', str(uuid.uuid4()))
        request.request_id = request_id
        
        # Track request start time
        request.start_time = time.time()
        
        # Extract user information
        user_id = None
        username = None
        if hasattr(request, 'user') and request.user.is_authenticated:
            user_id = request.user.id
            username = request.user.username
        
        # Extract client information from request data/params (if available)
        client_id = None
        if request.method in ['POST', 'PUT', 'PATCH']:
            # Try to get client_id from POST data
            client_id = request.POST.get('client_id') or request.GET.get('client_id')
        elif request.method == 'GET':
            client_id = request.GET.get('client_id')
        
        # Convert client_id to int if it exists
        if client_id:
            try:
                client_id = int(client_id)
            except (ValueError, TypeError):
                client_id = None
        
        # Set logging context
        set_logging_context(
            request_id=request_id,
            user_id=user_id,
            username=username,
            client_id=client_id
        )
        
        # Log incoming request
        logger.info(
            "Request received",
            extra={
                'event': 'request_started',
                'method': request.method,
                'path': request.path,
                'query_string': request.META.get('QUERY_STRING', ''),
                'remote_addr': self._get_client_ip(request),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            }
        )
    
    def process_response(self, request, response):
        """
        Process response and log completion.
        
        Args:
            request: Django HttpRequest object
            response: Django HttpResponse object
            
        Returns:
            Response object
        """
        # Calculate request duration
        duration_ms = 0
        if hasattr(request, 'start_time'):
            duration_ms = (time.time() - request.start_time) * 1000
        
        # Log response
        logger.info(
            "Request completed",
            extra={
                'event': 'request_completed',
                'method': request.method,
                'path': request.path,
                'status_code': response.status_code,
                'duration_ms': round(duration_ms, 2),
                'content_length': len(response.content) if hasattr(response, 'content') else 0,
            }
        )
        
        # Add request ID to response headers for client tracking
        if hasattr(request, 'request_id'):
            response['X-Request-ID'] = request.request_id
        
        # Clear logging context
        clear_logging_context()
        
        return response
    
    def process_exception(self, request, exception):
        """
        Process exceptions that occur during request handling.
        
        Args:
            request: Django HttpRequest object
            exception: Exception that was raised
        """
        # Calculate request duration
        duration_ms = 0
        if hasattr(request, 'start_time'):
            duration_ms = (time.time() - request.start_time) * 1000
        
        # Log the exception with full context
        logger.error(
            "Request failed with exception",
            extra={
                'event': 'request_failed',
                'method': request.method,
                'path': request.path,
                'duration_ms': round(duration_ms, 2),
                'exception_type': type(exception).__name__,
                'exception_message': str(exception),
            },
            exc_info=True
        )
        
        # Don't clear context yet - let process_response handle it
        # This allows exception handlers to still have context
        
        return None  # Continue with normal exception handling
    
    @staticmethod
    def _get_client_ip(request):
        """
        Get the client IP address from the request.
        
        Args:
            request: Django HttpRequest object
            
        Returns:
            Client IP address as string
        """
        # Check for X-Forwarded-For header (when behind proxy/load balancer)
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            # Take the first IP if multiple are present
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
