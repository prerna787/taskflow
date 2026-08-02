"""
Custom middleware: logs method, path, and processing time (ms) for every
request that hits the app.
"""
import time
import logging

logger = logging.getLogger("taskflow.requests")
logging.basicConfig(level=logging.INFO, format="%(message)s")


async def log_requests_middleware(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        f"{request.method} {request.url.path} -> {response.status_code} "
        f"({duration_ms:.2f} ms)"
    )
    return response
