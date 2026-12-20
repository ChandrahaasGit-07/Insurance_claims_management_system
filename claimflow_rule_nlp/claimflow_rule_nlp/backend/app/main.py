from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import get_settings
from .api.routes import r
s=get_settings(); app=FastAPI(title=s.app_name,version="1.0.0",description="Insurance claims assistant using deterministic rules and lightweight NLP")
app.add_middleware(CORSMiddleware,allow_origins=s.cors_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(r)
@app.get("/")
def root(): return {"service":s.app_name,"docs":"/docs","health":"/api/v1/health"}
