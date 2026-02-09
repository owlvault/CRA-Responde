"""Authentication utilities for SABIA API"""

import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict

from fastapi import Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext

from models import UserModel, UserRole

logger = logging.getLogger(__name__)

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
if not SECRET_KEY:
    import secrets
    SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning("JWT_SECRET_KEY not set, using auto-generated key (will change on restart)")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def get_user_by_email(db, email: str) -> Optional[Dict]:
    return await db.users.find_one({"email": email.lower()}, {"_id": 0})


async def get_user_by_id(db, user_id: str) -> Optional[Dict]:
    return await db.users.find_one({"id": user_id}, {"_id": 0})


def get_current_user_factory(db):
    """Factory to create get_current_user with db dependency"""
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict:
        token = credentials.credentials
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            if user_id is None:
                raise HTTPException(status_code=401, detail="Token inválido")
        except JWTError:
            raise HTTPException(status_code=401, detail="Token inválido o expirado")
        
        user = await get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Usuario no encontrado")
        if not user.get("is_active", True):
            raise HTTPException(status_code=401, detail="Usuario desactivado")
        return user
    return get_current_user


def get_current_admin_factory(get_current_user):
    """Factory to create get_current_admin with dependency"""
    async def get_current_admin(current_user: Dict = Depends(get_current_user)) -> Dict:
        if current_user.get("role") != UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Acceso denegado. Se requiere rol de administrador.")
        return current_user
    return get_current_admin


async def create_default_admin(db):
    """Create default admin user if no users exist"""
    count = await db.users.count_documents({})
    if count == 0:
        admin = UserModel(
            email="admin@sabia.com",
            name="Administrador",
            role=UserRole.ADMIN,
            hashed_password=get_password_hash("admin123")
        )
        doc = admin.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        logger.info("Default admin user created: admin@sabia.com / admin123")
