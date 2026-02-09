"""User management routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List
from datetime import datetime

from models import UserRole, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


def setup_user_routes(db, get_current_admin, get_user_by_id):
    """Setup user management routes with dependencies"""
    
    @router.get("", response_model=List[UserResponse])
    async def list_users(current_admin: Dict = Depends(get_current_admin)):
        """List all users (admin only)"""
        users = await db.users.find({}, {"_id": 0, "hashed_password": 0}).to_list(100)
        result = []
        for u in users:
            result.append(UserResponse(
                id=u['id'],
                email=u['email'],
                name=u['name'],
                role=u['role'],
                is_active=u.get('is_active', True),
                assigned_petitions_count=len(u.get('assigned_petitions', [])),
                created_at=datetime.fromisoformat(u['created_at']) if isinstance(u['created_at'], str) else u['created_at']
            ))
        return result

    @router.put("/{user_id}/toggle-active")
    async def toggle_user_active(user_id: str, current_admin: Dict = Depends(get_current_admin)):
        """Toggle user active status (admin only)"""
        user = await get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        if user_id == current_admin['id']:
            raise HTTPException(status_code=400, detail="No puede desactivarse a sí mismo")
        
        new_status = not user.get('is_active', True)
        await db.users.update_one({"id": user_id}, {"$set": {"is_active": new_status}})
        
        return {"message": f"Usuario {'activado' if new_status else 'desactivado'}", "is_active": new_status}

    @router.delete("/{user_id}")
    async def delete_user(user_id: str, current_admin: Dict = Depends(get_current_admin)):
        """Delete a user (admin only)"""
        user = await get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        if user_id == current_admin['id']:
            raise HTTPException(status_code=400, detail="No puede eliminarse a sí mismo")
        
        await db.petitions.update_many(
            {"assigned_to": user_id},
            {"$set": {"assigned_to": None}}
        )
        
        await db.users.delete_one({"id": user_id})
        return {"message": "Usuario eliminado"}

    @router.post("/{user_id}/assign-petitions")
    async def assign_petitions_to_user(user_id: str, petition_ids: List[str], current_admin: Dict = Depends(get_current_admin)):
        """Assign petitions to a validator (admin only)"""
        user = await get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
        if user['role'] != UserRole.VALIDATOR:
            raise HTTPException(status_code=400, detail="Solo se pueden asignar peticiones a validadores")
        
        for pid in petition_ids:
            await db.petitions.update_one(
                {"id": pid},
                {"$set": {"assigned_to": user_id}}
            )
        
        current_assigned = user.get('assigned_petitions', [])
        new_assigned = list(set(current_assigned + petition_ids))
        await db.users.update_one({"id": user_id}, {"$set": {"assigned_petitions": new_assigned}})
        
        return {"message": f"{len(petition_ids)} peticiones asignadas", "total_assigned": len(new_assigned)}

    @router.post("/auto-assign-iteration/{iteration_number}")
    async def auto_assign_iteration_petitions(iteration_number: int, current_admin: Dict = Depends(get_current_admin)):
        """Auto-distribute iteration petitions among validators (admin only)"""
        validators = await db.users.find({"role": UserRole.VALIDATOR, "is_active": True}, {"_id": 0}).to_list(100)
        if not validators:
            raise HTTPException(status_code=400, detail="No hay validadores activos")
        
        petitions = await db.petitions.find(
            {"iteration_generated": iteration_number, "response": {"$ne": None}, "assigned_to": None},
            {"_id": 0, "id": 1}
        ).to_list(1000)
        
        if not petitions:
            raise HTTPException(status_code=400, detail="No hay peticiones sin asignar en esta iteración")
        
        petition_ids = [p['id'] for p in petitions]
        assignments = {v['id']: [] for v in validators}
        
        for i, pid in enumerate(petition_ids):
            validator_id = validators[i % len(validators)]['id']
            assignments[validator_id].append(pid)
        
        for validator_id, pids in assignments.items():
            if pids:
                for pid in pids:
                    await db.petitions.update_one({"id": pid}, {"$set": {"assigned_to": validator_id}})
                
                validator = await get_user_by_id(validator_id)
                current = validator.get('assigned_petitions', [])
                await db.users.update_one(
                    {"id": validator_id},
                    {"$set": {"assigned_petitions": list(set(current + pids))}}
                )
        
        return {
            "message": f"{len(petition_ids)} peticiones distribuidas entre {len(validators)} validadores",
            "distribution": {v['name']: len(assignments[v['id']]) for v in validators}
        }
    
    return router
