from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_name:str="ClaimFlow Rule NLP Assistant"; jwt_secret:str="change-me"; jwt_algorithm:str="HS256"; access_token_minutes:int=60; max_query_length:int=1000; cors_origins:str="http://localhost:5173"
    base_dir:Path=Path(__file__).resolve().parents[1]
    users_file:Path=base_dir/"data/users.json"; claims_file:Path=base_dir/"data/claims.json"; rules_file:Path=base_dir/"data/rules.json"
    model_config=SettingsConfigDict(env_file=".env",extra="ignore")
    @property
    def cors_list(self): return [x.strip() for x in self.cors_origins.split(",") if x.strip()]
@lru_cache
def get_settings(): return Settings()
