import re
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

class LoginReq(BaseModel):
    model_config=ConfigDict(extra="forbid")
    email: str=Field(min_length=3,max_length=254)
    password: SecretStr=Field(min_length=1,max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls,value):
        value=value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+",value):
            raise ValueError("Enter a valid email address")
        return value

class RegisterReq(LoginReq):
    name: str=Field(min_length=2,max_length=80)
    role: Literal["customer","restaurant","rider"]
    password: SecretStr=Field(min_length=10,max_length=128)

    @field_validator("name")
    @classmethod
    def normalize_name(cls,value):
        value=value.strip()
        if len(value)<2:
            raise ValueError("Name must contain at least 2 characters")
        return value

class UserProfile(BaseModel):
    id: UUID
    name: str
    email: str|None=None
    role: str
    capacity: int

class AuthResponse(BaseModel):
    token: str
    user: UserProfile
