from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str


class ValidationCheck(BaseModel):
    name: str
    passed: bool
    message: str
    blocking: bool = True
