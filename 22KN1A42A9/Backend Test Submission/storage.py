from datetime import datetime, timedelta

url_db = {}
click_logs = {}

def save_url(short_id: str, long_url: str, validity_minutes: int):
    expiry = datetime.utcnow() + timedelta(minutes=validity_minutes)
    url_db[short_id] = {
        "url": long_url,
        "created_at": datetime.utcnow(),
        "expiry": expiry,
        "clicks": 0
    }
    return expiry

def get_url(short_id: str):
    return url_db.get(short_id)

def log_click(short_id: str, source: str = None):
    if short_id in url_db:
        url_db[short_id]["clicks"] += 1
        click_logs.setdefault(short_id, []).append({
            "timestamp": datetime.utcnow().isoformat(),
            "source": source
        })

def cleanup_expired():
    now = datetime.utcnow()
    expired = [sid for sid, data in url_db.items() if data["expiry"] < now]
    for sid in expired:
        del url_db[sid]
        if sid in click_logs:
            del click_logs[sid]

def get_all_data():
    return {
        "urls": url_db,
        "click_logs": click_logs
    }
