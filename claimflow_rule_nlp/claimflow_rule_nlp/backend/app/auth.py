import hashlib,hmac,json
from datetime import datetime,timedelta,timezone
from pathlib import Path
import jwt
from fastapi import Depends,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from .config import get_settings
security=HTTPBearer()
def _users(): return json.loads(Path(get_settings().users_file).read_text())
def _digest(v): return hashlib.sha256(v.encode()).hexdigest()
def authenticate(username,password):
    for u in _users():
        if u["username"]==username and hmac.compare_digest(_digest(password),_digest(u["password"])): return u
    return None
def create_token(user):
    s=get_settings(); now=datetime.now(timezone.utc); return jwt.encode({"sub":user["username"],"role":user["role"],"iat":now,"exp":now+timedelta(minutes=s.access_token_minutes)},s.jwt_secret,algorithm=s.jwt_algorithm)
def current_user(c:HTTPAuthorizationCredentials=Depends(security)):
    s=get_settings()
    try:
        p=jwt.decode(c.credentials,s.jwt_secret,algorithms=[s.jwt_algorithm]); return {"username":p["sub"],"role":p.get("role","user")}
    except jwt.PyJWTError as e: raise HTTPException(401,"Invalid or expired token") from e
