
from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field

from gateway.soap_client import fetch_citizen_record
from gateway.security import require_partner
from gateway.request_logger import log_requests

app = FastAPI(
    title="Secure API Integration Gateway",
    description="REST to SOAP Integration Gateway",
    version="1.0.0"
)

app.middleware("http")(log_requests)

class CitizenRequest(BaseModel):
    record_id: str = Field(pattern=r"^record-[0-9]{3}$")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "API Gateway",
        "version": "1.0.0"
    }


@app.post("/api/v1/citizens/lookup")
async def citizen_lookup(
    request: CitizenRequest,
    partner: str = Depends(require_partner)
):
    return await fetch_citizen_record(request.record_id)
