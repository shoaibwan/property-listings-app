# backend/app/main.py

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import os
import httpx

# Initialize FastAPI app
app = FastAPI(title="ZAP Orchestrator - Health & Basic APIs")

# Get ZAP API URL from environment (default: local)
ZAP_API_URL = os.getenv("ZAP_API_URL", "http://localhost:8080")


class PassiveScanRequest(BaseModel):
    """Request model for passive scan."""
    target_url: HttpUrl  # validates it's a proper URL


@app.get("/health")
async def health():
    """
    Return health of this service plus ZAP version if reachable.
    This endpoint ensures the backend can talk to the ZAP API.
    """
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            # Hit ZAP root endpoint (returns HTML)
            await client.get(f"{ZAP_API_URL}/")

            # Query ZAP version through JSON API
            v = await client.get(f"{ZAP_API_URL}/JSON/core/view/version/")
            if v.status_code == 200:
                return {"status": "ok", "zap": v.json()}
            else:
                return {"status": "ok", "zap": None}
        except Exception as e:
            # If ZAP is unreachable, raise 503
            raise HTTPException(status_code=503, detail=f"ZAP unreachable: {e}")


@app.post("/scans/passive")
async def create_passive_scan(req: PassiveScanRequest):
    """
    Trigger a simple passive spider using ZAP (proof-of-concept endpoint).

    In production this endpoint would:
    - Create a scan job entry in DB
    - Push the job into a worker queue (e.g., Celery)
    - Worker would orchestrate scan through ZAP API

    For now, this directly triggers a scan and returns alerts.
    """
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            # (POC) Access the target URL. In real use, requests should go via ZAP proxy.
            await client.get(str(req.target_url))

            # Query ZAP alerts for this base URL
            alerts = await client.get(
                f"{ZAP_API_URL}/JSON/core/view/alerts/?baseurl={req.target_url}"
            )

            return {"created": True, "alerts": alerts.json()}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
