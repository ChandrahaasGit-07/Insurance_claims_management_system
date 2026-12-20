from pydantic import BaseModel,Field
class LoginRequest(BaseModel): username:str; password:str
class TokenResponse(BaseModel): access_token:str; token_type:str="bearer"; username:str; role:str
class ChatRequest(BaseModel): message:str=Field(min_length=1,max_length=1000)
class ChatResponse(BaseModel): intent:str; answer:str; claim_id:str|None=None; rule_based:bool=True; confidence:float
