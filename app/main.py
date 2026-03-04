from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions import AppException
from app.generated.models import ErrorResponse, ErrorCode
from app.routers import auth, orders, products, promo_codes

import yaml
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="Marketplace API",
    description="SOA Homework 2 — Marketplace REST API",
    version="1.0.0",
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    try:
        with open("openapi/product-api.yaml", "r", encoding="utf-8") as f:
            openapi_schema = yaml.safe_load(f)
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    except Exception as e:
                                                   
        return get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )

app.openapi = custom_openapi

import json
import logging
import time
from datetime import datetime, timezone
from uuid import uuid4
from starlette.types import Message

logger = logging.getLogger("api_logger")
logger.setLevel(logging.INFO)
logger.handlers.clear()
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter('%(message)s'))
logger.addHandler(handler)

@app.middleware("http")
async def json_log_middleware(request: Request, call_next):
    request_id = str(uuid4())
    start_time = time.time()
    
    body_text = None
    if request.method in ["POST", "PUT", "DELETE"]:
        body_bytes = await request.body()
        if body_bytes:
            try:
                body_json = json.loads(body_bytes)
                if "password" in body_json:
                    body_json["password"] = "***MASKED***"
                body_text = json.dumps(body_json, ensure_ascii=False)
            except Exception:
                body_text = body_bytes.decode('utf-8', errors='replace')
        
        async def receive() -> Message:
            return {"type": "http.request", "body": body_bytes}
        request._receive = receive

    response = await call_next(request)
    
    response.headers["X-Request-Id"] = request_id
    
    duration_ms = int((time.time() - start_time) * 1000)
    
    user_id = request.headers.get("X-User-Id")
    if hasattr(request.state, "user_id"):
        user_id = request.state.user_id
        
    log_data = {
        "request_id": request_id,
        "method": request.method,
        "endpoint": request.url.path,
        "status_code": response.status_code,
        "duration_ms": duration_ms,
        "user_id": user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if body_text is not None:
        log_data["request_body"] = body_text
        
    logger.info(json.dumps(log_data))
    
    return response

app.include_router(auth.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")
app.include_router(orders.router, prefix="/api/v1")
app.include_router(promo_codes.router, prefix="/api/v1")

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
                                                 
    body = ErrorResponse(
        error_code=exc.error_code,                                                 
        message=exc.message,
        details=exc.details,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=body.model_dump(exclude_none=True),
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
                                                                  
    details = {}
    for error in exc.errors():
                                            
        field_path = ".".join(str(loc) for loc in error["loc"][1:]) if len(error["loc"]) > 1 else str(error["loc"][0])
        details[field_path] = error["msg"]

    body = ErrorResponse(
        error_code="VALIDATION_ERROR",
        message="Ошибка валидации входных данных",
        details=details,
    )
    return JSONResponse(
        status_code=400,
        content=body.model_dump(exclude_none=True),
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
                                          
    body = ErrorResponse(
        error_code="INTERNAL_ERROR",
        message="Внутренняя ошибка сервера",
    )
    return JSONResponse(
        status_code=500,
        content=body.model_dump(exclude_none=True),
    )

@app.get("/health")
async def health_check():
    return {"status": "ok"}
