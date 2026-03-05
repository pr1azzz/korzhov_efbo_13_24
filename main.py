from fastapi import FastAPI, HTTPException, Header, Request, Response, Depends, Form
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Optional
import uuid
import re
from pydantic import BaseModel

from models import UserCreate, UserResponse, CommonHeaders
from products import sample_products, products_dict
from auth import create_session_token, verify_session_token, users_db
from config import SESSION_MAX_AGE, REFRESH_THRESHOLD

app = FastAPI(title="Контрольная работа №2")

# модель для логина
class LoginData(BaseModel):
    username: str
    password: str

# ============= задание 3.1 =============
@app.post("/create_user", response_model=UserResponse)
async def create_user(user: UserCreate):
    """Создание пользователя (POST /create_user)"""
    return user

# ============= задание 3.2 =============
@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """Получение продукта по ID"""
    product = products_dict.get(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@app.get("/products/search")
async def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10
):
    """Поиск продуктов по ключевому слову и категории"""
    results = []
    for product in sample_products:
        if keyword.lower() in product["name"].lower():
            if category and product["category"].lower() != category.lower():
                continue
            results.append(product)
    
    return results[:limit]

# ============= Задание 5.1, 5.2, 5.3 =============
@app.post("/login")
async def login(login_data: LoginData, response: Response):
    """Вход в систему (JSON) - устанавливает session_token cookie"""
    username = login_data.username
    password = login_data.password
    
    # проверка учетных данных
    user = users_db.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # генерация user_id в формате UUID
    user_id = str(uuid.uuid4())
    
    # создание подписанного токена
    session_token = create_session_token(user_id)
    
    # установка cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=SESSION_MAX_AGE,
        secure=False,  # false для тестирования без HTTPS
        samesite="lax"
    )
    
    return {"message": "Login successful", "user_id": user_id}

@app.post("/login-form")
async def login_form(
    response: Response,
    username: str = Form(...),
    password: str = Form(...)
):
    """Вход в систему (Form data) - альтернативный вариант"""
    # проверка учетных данных
    user = users_db.get(username)
    if not user or user["password"] != password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # генерация user_id в формате UUID
    user_id = str(uuid.uuid4())
    
    # создание подписанного токена
    session_token = create_session_token(user_id)
    
    # установка cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=SESSION_MAX_AGE,
        secure=False,
        samesite="lax"
    )
    
    return {"message": "Login successful", "user_id": user_id}

@app.get("/profile")
async def profile(request: Request, response: Response):
    """Защищенный профиль с динамическим временем сессии"""
    # получение cookie
    session_token = request.cookies.get("session_token")
    if not session_token:
        return JSONResponse(
            status_code=401,
            content={"message": "Unauthorized - No session token"}
        )
    
    # проверка подписи токена
    result = verify_session_token(session_token)
    if not result:
        return JSONResponse(
            status_code=401,
            content={"message": "Invalid session"}
        )
    
    user_id, timestamp = result
    current_time = int(datetime.utcnow().timestamp())
    time_diff = current_time - timestamp
    
    # проверка срока действия (5 минут)
    if time_diff > SESSION_MAX_AGE:
        return JSONResponse(
            status_code=401,
            content={"message": "Session expired"}
        )
    
    # обновление сессии если прошло больше 3 минут
    if time_diff >= REFRESH_THRESHOLD:
        new_token = create_session_token(user_id)
        response.set_cookie(
            key="session_token",
            value=new_token,
            httponly=True,
            max_age=SESSION_MAX_AGE,
            secure=False,
            samesite="lax"
        )
    
    return {
        "user_id": user_id,
        "message": "Profile accessed successfully",
        "time_elapsed": time_diff,
        "session_valid_until": current_time + (SESSION_MAX_AGE - time_diff)
    }

@app.get("/user")
async def get_user(request: Request):
    """Простой защищенный маршрут (задание 5.1)"""
    session_token = request.cookies.get("session_token")
    if not session_token:
        return JSONResponse(
            status_code=401,
            content={"message": "Unauthorized"}
        )
    
    result = verify_session_token(session_token)
    if not result:
        return JSONResponse(
            status_code=401,
            content={"message": "Unauthorized"}
        )
    
    return {
        "username": "user123",
        "email": "user@example.com",
        "message": "Profile info"
    }

# ============= задание 5.4 =============
@app.get("/headers-simple")
async def get_headers_simple(
    user_agent: Optional[str] = Header(None),
    accept_language: Optional[str] = Header(None)
):
    """Простое получение заголовков (без валидации)"""
    # проверка на отсутствие заголовков
    if not user_agent or not accept_language:
        raise HTTPException(
            status_code=400,
            detail="Missing required headers: User-Agent and Accept-Language are required"
        )
    
    return {
        "User-Agent": user_agent,
        "Accept-Language": accept_language
    }

@app.get("/info-simple")
async def get_info_simple(
    request: Request,
    response: Response,
    user_agent: Optional[str] = Header(None),
    accept_language: Optional[str] = Header(None)
):
    """Простое получение информации с заголовками (без валидации)"""
    # проверка на отсутствие заголовков
    if not user_agent or not accept_language:
        raise HTTPException(
            status_code=400,
            detail="Missing required headers: User-Agent and Accept-Language are required"
        )
    
    # простая проверка формата Accept-Language
    if accept_language and not re.match(r'^[a-zA-Z-,;q=0-9.]+$', accept_language):
        raise HTTPException(
            status_code=400,
            detail="Invalid Accept-Language format"
        )
    
    server_time = datetime.utcnow().isoformat()
    response.headers["X-Server-Time"] = server_time
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": user_agent,
            "Accept-Language": accept_language
        }
    }

# ============= задание 5.5 (с Pydantic моделью и валидацией) =============
@app.get("/headers")
async def get_headers_with_model(
    headers: CommonHeaders = Depends()
):
    """
    Получение заголовков с использованием Pydantic модели
    - Автоматическая валидация форматов
    - Автоматическая проверка обязательных полей
    - Чистый и переиспользуемый код
    """
    return headers

@app.get("/info")
async def get_info_with_model(
    headers: CommonHeaders = Depends(),
    response: Response = None
):
    """
    Получение информации с заголовками используя Pydantic модель
    - Переиспользование той же модели валидации
    - Добавление серверного времени в заголовки ответа
    """
    # установка серверного времени в заголовок ответа
    server_time = datetime.utcnow().isoformat()
    response.headers["X-Server-Time"] = server_time
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": headers
    }

# дополнительный маршрут для демонстрации обработки ошибок
@app.get("/headers-debug")
async def headers_debug(request: Request):
    """
    Отладочный маршрут для просмотра всех заголовков
    """
    all_headers = dict(request.headers)
    return {
        "all_headers": all_headers,
        "user_agent": request.headers.get("user-agent"),
        "accept_language": request.headers.get("accept-language"),
        "has_required": all([
            request.headers.get("user-agent"),
            request.headers.get("accept-language")
        ])
    }

# =============обработчики ошибок =============
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Кастомный обработчик HTTP исключений"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code,
            "path": request.url.path
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Обработчик всех остальных исключений"""
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "detail": str(exc) if app.debug else "An unexpected error occurred",
            "path": request.url.path
        }
    )

# ============= запуск приложения =============
if __name__ == "__main__":
    import uvicorn
    print("🚀 Сервер запускается на http://127.0.0.1:8000")
    print("📚 Документация Swagger: http://127.0.0.1:8000/docs")
    print("📚 Документация ReDoc: http://127.0.0.1:8000/redoc")
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)