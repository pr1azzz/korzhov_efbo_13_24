import secrets

SECRET_KEY = secrets.token_urlsafe(32)  # Генерация секретного ключа
SESSION_MAX_AGE = 300  # 5 минут в секундах
REFRESH_THRESHOLD = 180  # 3 минуты (порог для обновления)