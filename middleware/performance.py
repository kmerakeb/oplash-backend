# quiz_app/middleware/performance.py
import time
from django.utils.deprecation import MiddlewareMixin

class PerformanceMiddleware(MiddlewareMixin):
    """Logs the time each request takes."""
    def process_request(self, request):
        request._start_time = time.time()

    def process_response(self, request, response):
        duration = (time.time() - getattr(request, '_start_time', time.time())) * 1000
        print(f"[Performance] {request.path} took {duration:.2f}ms")
        return response
