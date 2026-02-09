"""Iteration routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from typing import Dict, List
from datetime import datetime, timezone
import pandas as pd
import logging

from models import IterationModel, FeedbackBatch

router = APIRouter(tags=["Iterations"])
logger = logging.getLogger(__name__)


def setup_iteration_routes(db, get_current_user, get_state, update_state, get_config,
                           get_approved_examples, get_relevant_context, 
                           generate_response_with_gemini, cluster_questions_hdbscan,
                           select_representative_samples, generate_no_data_report,
                           DATA_OUTPUT_DIR, ML_LITE_MODE=False):
    """Setup iteration routes with dependencies"""
    
    @router.get("/iterations")
    async def list_iterations():
        iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", -1).to_list(100)
        for it in iterations:
            for field in ['started_at', 'completed_at', 'created_at']:
                if isinstance(it.get(field), str):
                    it[field] = datetime.fromisoformat(it[field])
        return iterations

    @router.post("/iterations/start")
    async def start_iteration():
        state = await get_state()
        config = await get_config()
        
        if state.status not in ['ready', 'awaiting_feedback', 'idle']:
            if state.current_iteration >= config.max_iterations:
                raise HTTPException(status_code=400, detail="Máximo de iteraciones alcanzado")
        
        new_iteration_num = state.current_iteration + 1
        
        unprocessed = await db.petitions.find(
            {"response": None},
            {"_id": 0}
        ).to_list(1000)
        
        if not unprocessed:
            raise HTTPException(status_code=400, detail="No hay peticiones pendientes de procesar")
        
        sample_size = min(config.sample_size_per_iteration, len(unprocessed))
        questions = [p['question'] for p in unprocessed]
        
        cluster_info = cluster_questions_hdbscan(questions, min_cluster_size=3, use_lite_mode=ML_LITE_MODE)
        sample_ids = select_representative_samples(unprocessed, cluster_info, sample_size)
        
        logger.info(f"Iteration {new_iteration_num}: Selected {len(sample_ids)} samples using {cluster_info['method']} clustering ({cluster_info['n_clusters']} clusters)")
        
        iteration = IterationModel(
            iteration_number=new_iteration_num,
            status="in_progress",
            total_questions=len(sample_ids),
            started_at=datetime.now(timezone.utc)
        )
        
        it_dict = iteration.model_dump()
        for field in ['started_at', 'completed_at', 'created_at']:
            if it_dict.get(field):
                it_dict[field] = it_dict[field].isoformat()
        
        it_dict['clustering_method'] = cluster_info['method']
        it_dict['n_clusters'] = cluster_info['n_clusters']
        
        await db.iterations.insert_one(it_dict)
        
        await update_state({
            "current_iteration": new_iteration_num,
            "status": "processing"
        })
        
        approved_examples = await get_approved_examples(db)
        total_cost = 0.0
        total_tokens_in = 0
        total_tokens_out = 0
        
        for pet_id in sample_ids:
            petition = await db.petitions.find_one({"id": pet_id}, {"_id": 0})
            if not petition:
                continue
            
            cached = await db.petitions.find_one(
                {"question_hash": petition['question_hash'], "response": {"$ne": None}, "id": {"$ne": pet_id}},
                {"_id": 0}
            )
            
            if cached:
                await db.petitions.update_one(
                    {"id": pet_id},
                    {"$set": {
                        "response": cached['response'],
                        "is_cached": True,
                        "iteration_generated": new_iteration_num
                    }}
                )
                continue
            
            context, has_relevant_data, relevance_score = get_relevant_context(petition['question'])
            result = await generate_response_with_gemini(
                petition['question'],
                context,
                approved_examples,
                has_relevant_data=has_relevant_data
            )
            
            config = await get_config()
            cost = (result['tokens_input'] / 1_000_000) * config.cost_per_million_input
            cost += (result['tokens_output'] / 1_000_000) * config.cost_per_million_output
            
            total_cost += cost
            total_tokens_in += result['tokens_input']
            total_tokens_out += result['tokens_output']
            
            no_data_flag = result.get('no_training_data', False)
            
            await db.petitions.update_one(
                {"id": pet_id},
                {"$set": {
                    "response": result['response'],
                    "tokens_input": result['tokens_input'],
                    "tokens_output": result['tokens_output'],
                    "cost": round(cost, 6),
                    "iteration_generated": new_iteration_num,
                    "no_training_data": no_data_flag,
                    "relevance_score": round(relevance_score, 3)
                }}
            )
        
        no_data_report = await generate_no_data_report(new_iteration_num)
        
        await db.iterations.update_one(
            {"id": iteration.id},
            {"$set": {
                "status": "awaiting_feedback",
                "processed_questions": sample_size,
                "total_cost": round(total_cost, 4),
                "total_tokens_input": total_tokens_in,
                "total_tokens_output": total_tokens_out,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "questions_without_data": no_data_report.get('count', 0)
            }}
        )
        
        current_state = await get_state()
        await update_state({
            "status": "awaiting_feedback",
            "total_cost_real": round(current_state.total_cost_real + total_cost, 4),
            "processed_petitions": current_state.processed_petitions + sample_size
        })
        
        return {
            "iteration_id": iteration.id,
            "iteration_number": new_iteration_num,
            "questions_processed": sample_size,
            "cost": round(total_cost, 4)
        }

    @router.get("/iterations/{iteration_id}/petitions")
    async def get_iteration_petitions(iteration_id: str):
        iteration = await db.iterations.find_one({"id": iteration_id}, {"_id": 0})
        if not iteration:
            raise HTTPException(status_code=404, detail="Iteración no encontrada")
        
        petitions = await db.petitions.find(
            {"iteration_generated": iteration['iteration_number']},
            {"_id": 0}
        ).to_list(1000)
        
        for p in petitions:
            if isinstance(p.get('created_at'), str):
                p['created_at'] = datetime.fromisoformat(p['created_at'])
        
        return petitions

    @router.post("/feedback")
    async def submit_feedback(feedback: FeedbackBatch, current_user: Dict = Depends(get_current_user)):
        """Submit feedback for petitions"""
        iteration = await db.iterations.find_one({"id": feedback.iteration_id}, {"_id": 0})
        if not iteration:
            raise HTTPException(status_code=404, detail="Iteración no encontrada")
        
        scores = []
        config = await get_config()
        
        for fb in feedback.feedbacks:
            scores.append(fb.score)
            is_approved = fb.score >= config.quality_threshold
            
            await db.petitions.update_one(
                {"id": fb.petition_id},
                {"$set": {
                    "human_score": fb.score,
                    "is_approved": is_approved,
                    "validated_by": current_user['id'],
                    "validated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        avg_quality = sum(scores) / len(scores) if scores else 0
        
        await db.iterations.update_one(
            {"id": feedback.iteration_id},
            {"$set": {
                "status": "completed",
                "avg_quality": round(avg_quality, 2)
            }}
        )
        
        state = await get_state()
        if avg_quality >= config.quality_threshold and state.current_iteration >= 2:
            await update_state({"status": "ready_for_production"})
        else:
            await update_state({"status": "ready"})
        
        return {
            "message": "Feedback registrado",
            "avg_quality": round(avg_quality, 2),
            "approved_count": sum(1 for s in scores if s >= config.quality_threshold)
        }

    @router.post("/process-all")
    async def process_all_pending():
        """Process all remaining petitions (production mode)"""
        state = await get_state()
        config = await get_config()
        
        pending = await db.petitions.find(
            {"response": None},
            {"_id": 0}
        ).to_list(10000)
        
        if not pending:
            return {"message": "No hay peticiones pendientes"}
        
        approved_examples = await get_approved_examples(db)
        total_cost = 0.0
        processed = 0
        
        for petition in pending:
            cached = await db.petitions.find_one(
                {"question_hash": petition['question_hash'], "response": {"$ne": None}, "id": {"$ne": petition['id']}},
                {"_id": 0}
            )
            
            if cached:
                await db.petitions.update_one(
                    {"id": petition['id']},
                    {"$set": {
                        "response": cached['response'],
                        "is_cached": True,
                        "iteration_generated": state.current_iteration
                    }}
                )
                processed += 1
                continue
            
            context, has_relevant_data, relevance_score = get_relevant_context(petition['question'])
            result = await generate_response_with_gemini(
                petition['question'],
                context,
                approved_examples,
                has_relevant_data=has_relevant_data
            )
            
            cost = (result['tokens_input'] / 1_000_000) * config.cost_per_million_input
            cost += (result['tokens_output'] / 1_000_000) * config.cost_per_million_output
            total_cost += cost
            
            await db.petitions.update_one(
                {"id": petition['id']},
                {"$set": {
                    "response": result['response'],
                    "tokens_input": result['tokens_input'],
                    "tokens_output": result['tokens_output'],
                    "cost": round(cost, 6),
                    "iteration_generated": state.current_iteration
                }}
            )
            processed += 1
        
        await update_state({
            "status": "completed",
            "processed_petitions": state.processed_petitions + processed,
            "total_cost_real": round(state.total_cost_real + total_cost, 4)
        })
        
        return {
            "message": "Procesamiento completo",
            "processed": processed,
            "total_cost": round(total_cost, 4)
        }
    
    return router
