import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://user:password@localhost/marketplace",
)

ORDER_CREATE_RATE_LIMIT_MINUTES = int(os.getenv("ORDER_CREATE_RATE_LIMIT_MINUTES", "1"))
ORDER_UPDATE_RATE_LIMIT_MINUTES = int(os.getenv("ORDER_UPDATE_RATE_LIMIT_MINUTES", "1"))

SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-change-it-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
