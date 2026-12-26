import os
import re
from fastapi.testclient import TestClient

os.environ.setdefault("TWIGGY_DB_PATH", ".pytest-twiggy.sqlite3")
from backend import main as commerce
from backend.main import app


def test_auth_expiry_order_history_rate_limit_and_email_verify(monkeypatch):
    class FakeSMTP:
        message = None
        def __init__(self,*args,**kwargs): pass
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def starttls(self): pass
        def login(self,*args): pass
        def send_message(self,message): FakeSMTP.message=message
    monkeypatch.setattr(commerce.smtplib,"SMTP",FakeSMTP)
    monkeypatch.setenv("SMTP_HOST","mail.test")
    monkeypatch.setenv("SMTP_FROM","twiggy@test.invalid")
    with TestClient(app) as client:
        assert client.get("/health").json()["catalogue"]=={"restaurants":120,"dishes":3000}
        assert client.get("/api/orders").status_code==401
        profile={"city":"Bengaluru","diet":"veg","allergens":[],"budget":500}
        email="verify-"+os.urandom(5).hex()+"@example.test"
        signup=client.post("/api/auth/signup",json={**profile,"name":"Test","email":email,"password":"test-pass-123"})
        assert signup.status_code==200 and signup.json()["verification_required"]
        assert client.post("/api/auth/login",json={"email":email,"password":"test-pass-123"}).status_code==403
        link=re.search(r"token=([^\s]+)",FakeSMTP.message.get_content()).group(1)
        assert client.get("/api/auth/verify",params={"token":link}).status_code==200
        token=client.post("/api/auth/login",json={"email":email,"password":"test-pass-123"}).json()["token"]
        headers={"Authorization":f"Bearer {token}"}
        assert client.get("/api/orders",headers=headers).json()["orders"]==[]
        expired=commerce.users[token]; expired["session_expires_at"]=0; commerce.users[token]=expired
        assert client.get("/api/profile",headers=headers).status_code==401
        monkeypatch.setenv("SMTP_HOST","")
        monkeypatch.setenv("RATE_LIMIT_PER_MINUTE","1")
        commerce.rate_windows.clear()
        assert client.get("/health").status_code==200
        assert client.get("/health").status_code==429
