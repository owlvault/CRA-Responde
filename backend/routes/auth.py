"""Authentication routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict
from datetime import datetime

from models import (
    UserCreate, UserLogin, UserModel, UserRole, 
    UserResponse, TokenResponse
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def setup_auth_routes(db, get_current_user, get_current_admin, 
                      get_user_by_email, verify_password, 
                      get_password_hash, create_access_token,
                      create_default_admin):
    """Setup authentication routes with dependencies"""
    
    @router.post("/register", response_model=UserResponse)
    async def register_user(user_data: UserCreate, current_admin: Dict = Depends(get_current_admin)):
        """Register a new user (admin only)"""
        existing = await get_user_by_email(user_data.email)
        if existing:
            raise HTTPException(status_code=400, detail="El email ya está registrado")
        
        if user_data.role not in [UserRole.ADMIN, UserRole.VALIDATOR]:
            raise HTTPException(status_code=400, detail="Rol inválido")
        
        user = UserModel(
            email=user_data.email.lower(),
            name=user_data.name,
            role=user_data.role,
            hashed_password=get_password_hash(user_data.password)
        )
        
        doc = user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        
        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            role=user.role,
            is_active=user.is_active,
            assigned_petitions_count=0,
            created_at=user.created_at
        )

    @router.post("/login", response_model=TokenResponse)
    async def login(credentials: UserLogin):
        """Login and get access token"""
        await create_default_admin()
        
        user = await get_user_by_email(credentials.email)
        if not user or not verify_password(credentials.password, user['hashed_password']):
            raise HTTPException(status_code=401, detail="Email o contraseña incorrectos")
        
        if not user.get('is_active', True):
            raise HTTPException(status_code=401, detail="Usuario desactivado")
        
        access_token = create_access_token(data={"sub": user['id'], "role": user['role']})
        
        return TokenResponse(
            access_token=access_token,
            user=UserResponse(
                id=user['id'],
                email=user['email'],
                name=user['name'],
                role=user['role'],
                is_active=user.get('is_active', True),
                assigned_petitions_count=len(user.get('assigned_petitions', [])),
                created_at=datetime.fromisoformat(user['created_at']) if isinstance(user['created_at'], str) else user['created_at']
            )
        )

    @router.get("/me", response_model=UserResponse)
    async def get_current_user_info(current_user: Dict = Depends(get_current_user)):
        """Get current user information"""
        return UserResponse(
            id=current_user['id'],
            email=current_user['email'],
            name=current_user['name'],
            role=current_user['role'],
            is_active=current_user.get('is_active', True),
            assigned_petitions_count=len(current_user.get('assigned_petitions', [])),
            created_at=datetime.fromisoformat(current_user['created_at']) if isinstance(current_user['created_at'], str) else current_user['created_at']
        )
    
    return router
