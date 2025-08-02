from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
import datetime

class CustomLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        with open("requests.log", "a") as log_file:
            log_file.write(f"{datetime.datetime.utcnow()} | REQUEST | {request.method} {request.url}\n")
        
        response = await call_next(request)

        with open("requests.log", "a") as log_file:
            log_file.write(f"{datetime.datetime.utcnow()} | RESPONSE | Status: {response.status_code}\n")
        
        return response
