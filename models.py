from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional
import re

# задание 3.1
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    age: Optional[int] = Field(None, gt=0, le=150)
    is_subscribed: Optional[bool] = False

# Задание 5.4
class CommonHeaders(BaseModel):
    user_agent: str = Field(..., alias="User-Agent")
    accept_language: str = Field(..., alias="Accept-Language")
    
    @field_validator('accept_language')
    def validate_accept_language(cls, v):
        # простая валидация формата Accept-Language
        pattern = r'^[a-zA-Z-]+(?:;q=[0-1]?\.[0-9]+)?(?:,[a-zA-Z-]+(?:;q=[0-1]?\.[0-9]+)?)*$'
        if not re.match(pattern, v):
            raise ValueError('Invalid Accept-Language format')
        return v

# модели для ответов
class UserResponse(BaseModel):
    name: str
    email: str
    age: Optional[int] = None
    is_subscribed: bool = False

class ProfileResponse(BaseModel):
    user_id: str
    username: str
    message: str
    # задание 5.5 - модель для заголовков с валидацией
class CommonHeaders(BaseModel):
    """Модель для обработки HTTP заголовков с валидацией"""
    
    # эти поля будут извлекаться из заголовков
    user_agent: str = Field(
        ..., 
        alias="user-agent",
        description="User-Agent header (e.g., Mozilla/5.0...)"
    )
    accept_language: str = Field(
        ..., 
        alias="accept-language",
        description="Accept-Language header (e.g., en-US,en;q=0.9,es;q=0.8)"
    )
    
    @field_validator('accept_language')
    @classmethod
    def validate_accept_language_format(cls, v: str) -> str:
        """Валидация формата Accept-Language заголовка"""
        if not v:
            raise ValueError('Accept-Language header is required')
        
        # проверка формата
        pattern = r'^[a-zA-Z-,;q=0-9.]+$'
        if not re.match(pattern, v):
            raise ValueError(
                'Invalid Accept-Language format. Expected format: "en-US,en;q=0.9,es;q=0.8"'
            )
        
        # проверка q-факторов
        parts = v.split(',')
        for part in parts:
            if ';q=' in part:
                try:
                    q_value = float(part.split(';q=')[1])
                    if q_value < 0 or q_value > 1:
                        raise ValueError(f'q-factor must be between 0 and 1, got {q_value}')
                except ValueError:
                    raise ValueError(f'Invalid q-factor value')
        
        return v
    
    @field_validator('user_agent')
    @classmethod
    def validate_user_agent(cls, v: str) -> str:
        """Валидация User-Agent заголовка"""
        if not v:
            raise ValueError('User-Agent header is required')
        if len(v) < 5:
            raise ValueError('User-Agent header is too short')
        return v
    
    class Config:
        populate_by_name = True
        extra = "forbid"