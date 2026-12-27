from .api.security_records import router as security_records_router
from .api.predictions import router as predictions_router
from .api.dashboard import router as dashboard_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.telemetry import router as telemetry_router
from .api.events import router as events_router, EVENTS
from .core.rate_limit import SecurityRateLimitMiddleware

app = FastAPI(title="Q-IoT Sentinel Backend", version="0.1.0")
app.add_middleware(SecurityRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type", "X-Backend-Token", "Authorization"]
)
@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(events_router)
app.include_router(telemetry_router)
app.include_router(dashboard_router)
app.include_router(predictions_router)
app.include_router(security_records_router)
