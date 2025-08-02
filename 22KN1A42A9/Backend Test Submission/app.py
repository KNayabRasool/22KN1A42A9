import sys, os
from fastapi import FastAPI, HTTPException, Request, Depends, Security
from fastapi.responses import RedirectResponse
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel, HttpUrl
from datetime import datetime
import string, random, asyncio

# Add path for middleware folder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'Logging Middleware')))

from middleware import CustomLoggingMiddleware
from storage import save_url, get_url, log_click, url_db, click_logs, get_all_data, cleanup_expired

app = FastAPI(title="URL Shortener Microservice", version="1.0.0")
app.add_middleware(CustomLoggingMiddleware)

API_KEY = "SECRET123"
API_KEY_NAME = "x-api-key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True

class ShortenRequest(BaseModel):
    url: HttpUrl
    validity: int = 30
    shortcode: str | None = None

def generate_shortcode(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

@app.on_event("startup")
async def start_cleanup_task():
    async def cleanup_task():
        while True:
            cleanup_expired()
            await asyncio.sleep(60)
    asyncio.create_task(cleanup_task())

@app.post("/shorturls", status_code=201, tags=["Short URLs"])
def create_short_url(data: ShortenRequest, auth: bool = Depends(verify_api_key)):
    short_id = data.shortcode or generate_shortcode()
    if short_id in url_db:
        raise HTTPException(status_code=409, detail="Shortcode already exists")
    expiry = save_url(short_id, data.url, data.validity)
    return {
        "shortLink": f"http://localhost:8000/{short_id}",
        "expiry": expiry.isoformat() + "Z"
    }

@app.get("/{short_id}", tags=["Redirection"])
def redirect_to_original(short_id: str, request: Request, auth: bool = Depends(verify_api_key)):
    record = get_url(short_id)
    if not record:
        raise HTTPException(status_code=404, detail="Shortcode not found")
    if datetime.utcnow() > record["expiry"]:
        raise HTTPException(status_code=410, detail="Short link expired")
    log_click(short_id, source=str(request.client.host))
    return RedirectResponse(record["url"], status_code=307)

@app.get("/shorturls/{short_id}", tags=["Analytics"])
def get_short_url_stats(short_id: str, auth: bool = Depends(verify_api_key)):
    record = get_url(short_id)
    if not record:
        raise HTTPException(status_code=404, detail="Shortcode not found")
    return {
        "shortcode": short_id,
        "original_url": record["url"],
        "created_at": record["created_at"].isoformat(),
        "expiry": record["expiry"].isoformat(),
        "clicks": record["clicks"],
        "click_logs": click_logs.get(short_id, [])
    }

@app.get("/debug/db", tags=["Debug"])
def debug_database(auth: bool = Depends(verify_api_key)):
    return get_all_data()

@app.get("/", tags=["Health Check"])
def home():
    return {"message": "URL Shortener Microservice is running!"}
