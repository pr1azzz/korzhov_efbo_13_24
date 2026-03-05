from itsdangerous import URLSafeTimedSerializer
from datetime import datetime
import uuid
from config import SECRET_KEY

serializer = URLSafeTimedSerializer(SECRET_KEY)

# "база данных" пользователей (для демо)
users_db = {
    "user123": {"password": "password123", "username": "user123"},
    "admin": {"password": "admin123", "username": "admin"}
}

def create_session_token(user_id: str) -> str:
    """Создание подписанного токена сессии"""
    timestamp = int(datetime.utcnow().timestamp())
    data = f"{user_id}.{timestamp}"
    return serializer.dumps(data)

def verify_session_token(token: str) -> tuple[str, int] | None:
    """Проверка токена и возврат (user_id, timestamp)"""
    try:
        data = serializer.loads(token, max_age=None)  # max_age проверяем отдельно
        user_id, timestamp = data.split('.')
        return user_id, int(timestamp)
    except:
        return None