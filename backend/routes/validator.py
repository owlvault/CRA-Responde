"""Validator routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict
from datetime import datetime

from models import UserRole, FeedbackBatch

router = APIRouter(prefix="/validator", tags=["Validator"])


def setup_validator_routes(db, get_current_user, get_config, get_state, update_state):
    """Setup validator routes with dependencies"""
    
    @router.get("/my-petitions")
    async def get_my_assigned_petitions(current_user: Dict = Depends(get_current_user)):
        """Get petitions assigned to current validator"""
        if current_user['role'] == UserRole.ADMIN:
            petitions = await db.petitions.find(
                {"response": {"$ne": None}},
                {"_id": 0}
            ).to_list(1000)
        else:
            petitions = await db.petitions.find(
                {"assigned_to": current_user['id']},
                {"_id": 0}
            ).to_list(1000)
        
        for p in petitions:
            if isinstance(p.get('created_at'), str):
                p['created_at'] = datetime.fromisoformat(p['created_at'])
        
        return {
            "petitions": petitions,
            "total": len(petitions),
            "pending_validation": sum(1 for p in petitions if p.get('human_score') is None)
        }

    @router.post("/submit-feedback")
    async def validator_submit_feedback(feedback: FeedbackBatch, current_user: Dict = Depends(get_current_user)):
        """Submit feedback for assigned petitions"""
        iteration = await db.iterations.find_one({"id": feedback.iteration_id}, {"_id": 0})
        if not iteration:
            raise HTTPException(status_code=404, detail="Iteración no encontrada")
        
        scores = []
        config = await get_config()
        
        for fb in feedback.feedbacks:
            petition = await db.petitions.find_one({"id": fb.petition_id}, {"_id": 0})
            if not petition:
                continue
            
            if current_user['role'] != UserRole.ADMIN and petition.get('assigned_to') != current_user['id']:
                continue
            
            scores.append(fb.score)
            is_approved = fb.score >= config.quality_threshold
            
            await db.petitions.update_one(
                {"id": fb.petition_id},
                {"$set": {
                    "human_score": fb.score,
                    "is_approved": is_approved,
                    "validated_by": current_user['id']
                }}
            )
        
        if not scores:
            raise HTTPException(status_code=400, detail="No se encontraron peticiones válidas para calificar")
        
        avg_quality = sum(scores) / len(scores)
        
        total_in_iter = await db.petitions.count_documents({"iteration_generated": iteration['iteration_number']})
        validated_in_iter = await db.petitions.count_documents({
            "iteration_generated": iteration['iteration_number'],
            "human_score": {"$ne": None}
        })
        
        if validated_in_iter >= total_in_iter:
            all_scores = await db.petitions.find(
                {"iteration_generated": iteration['iteration_number'], "human_score": {"$ne": None}},
                {"_id": 0, "human_score": 1}
            ).to_list(1000)
            
            overall_avg = sum(p['human_score'] for p in all_scores) / len(all_scores)
            
            await db.iterations.update_one(
                {"id": feedback.iteration_id},
                {"$set": {"status": "completed", "avg_quality": round(overall_avg, 2)}}
            )
            
            state = await get_state()
            if overall_avg >= config.quality_threshold and state.current_iteration >= 2:
                await update_state({"status": "ready_for_production"})
            else:
                await update_state({"status": "ready"})
        
        return {
            "message": "Feedback registrado",
            "validated_count": len(scores),
            "avg_quality": round(avg_quality, 2),
            "approved_count": sum(1 for s in scores if s >= config.quality_threshold),
            "iteration_progress": f"{validated_in_iter}/{total_in_iter}"
        }
    
    return router
