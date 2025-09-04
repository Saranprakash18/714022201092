import logging
import time
from django.http import HttpResponseServerError

logger = logging.getLogger('shortener')

class LoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        # Don't log admin requests to reduce noise
        if request.path.startswith('/admin/'):
            return self.get_response(request)
            
        start_time = time.time()
        
        try:
            response = self.get_response(request)
        except Exception as e:
            # Log the exception
            logger.error(f"Error processing request: {request.method} {request.path} - {str(e)}")
            # Re-raise the exception for Django to handle
            raise
        
        duration = time.time() - start_time
        
        log_data = {
            'method': request.method,
            'path': request.path,
            'status': response.status_code,
            'duration': duration,
            'client_ip': self.get_client_ip(request)
        }
        
        # Log at different levels based on status code
        if response.status_code >= 500:
            logger.error(
                f"{request.method} {request.path} {response.status_code} "
                f"{duration:.2f}s IP: {log_data['client_ip']}"
            )
        elif response.status_code >= 400:
            logger.warning(
                f"{request.method} {request.path} {response.status_code} "
                f"{duration:.2f}s IP: {log_data['client_ip']}"
            )
        else:
            logger.info(
                f"{request.method} {request.path} {response.status_code} "
                f"{duration:.2f}s IP: {log_data['client_ip']}"
            )
        
        return response
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip