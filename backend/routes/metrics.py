"""Metrics routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
from datetime import datetime
import numpy as np
import io
import logging

from models import StatsResponse, UserRole, TestRAGRequest

router = APIRouter(tags=["Metrics"])
logger = logging.getLogger(__name__)


class ValidatorMetricsResponse(BaseModel):
    validator_id: str
    validator_name: str
    total_validated: int
    validated_by_iteration: Dict[int, int]
    avg_score_given: float
    score_distribution: Dict[str, int]
    avg_validation_time_minutes: Optional[float]
    quality_trend: List[Dict[str, Any]]
    productivity_score: float


def setup_metrics_routes(db, get_current_user, get_current_admin, get_state, get_config,
                         get_relevant_context, generate_response_with_gemini, 
                         get_approved_examples, knowledge_collection, DATA_OUTPUT_DIR):
    """Setup metrics routes with dependencies"""

    async def calculate_validator_metrics(validator_id: str) -> Dict:
        """Calculate detailed metrics for a specific validator"""
        validated_petitions = await db.petitions.find(
            {"validated_by": validator_id, "human_score": {"$ne": None}},
            {"_id": 0}
        ).to_list(10000)
        
        total_validated = len(validated_petitions)
        
        if total_validated == 0:
            return {
                "validator_id": validator_id,
                "total_validated": 0,
                "validated_by_iteration": {},
                "avg_score_given": 0.0,
                "score_distribution": {"1-2": 0, "2-3": 0, "3-4": 0, "4-5": 0},
                "avg_validation_time_minutes": None,
                "quality_trend": [],
                "productivity_score": 0.0
            }
        
        validated_by_iteration = {}
        for p in validated_petitions:
            iter_num = p.get('iteration_generated', 0)
            validated_by_iteration[iter_num] = validated_by_iteration.get(iter_num, 0) + 1
        
        scores = [p['human_score'] for p in validated_petitions if p.get('human_score') is not None]
        avg_score = sum(scores) / len(scores) if scores else 0.0
        
        score_dist = {"1-2": 0, "2-3": 0, "3-4": 0, "4-5": 0}
        for score in scores:
            if score < 2:
                score_dist["1-2"] += 1
            elif score < 3:
                score_dist["2-3"] += 1
            elif score < 4:
                score_dist["3-4"] += 1
            else:
                score_dist["4-5"] += 1
        
        quality_trend = []
        for iter_num in sorted(validated_by_iteration.keys()):
            iter_scores = [p['human_score'] for p in validated_petitions 
                           if p.get('iteration_generated') == iter_num and p.get('human_score') is not None]
            if iter_scores:
                quality_trend.append({
                    "iteration": iter_num,
                    "avg_score": round(sum(iter_scores) / len(iter_scores), 2),
                    "count": len(iter_scores)
                })
        
        approval_rate = sum(1 for s in scores if s >= 4) / len(scores) if scores else 0
        score_variance = np.var(scores) if len(scores) > 1 else 0
        consistency_factor = max(0, 1 - (score_variance / 5))
        
        productivity_score = (
            min(total_validated / 50, 1) * 40 +
            approval_rate * 30 +
            consistency_factor * 30
        )
        
        return {
            "validator_id": validator_id,
            "total_validated": total_validated,
            "validated_by_iteration": validated_by_iteration,
            "avg_score_given": round(avg_score, 2),
            "score_distribution": score_dist,
            "avg_validation_time_minutes": None,
            "quality_trend": quality_trend,
            "productivity_score": round(productivity_score, 1),
            "approval_rate": round(approval_rate * 100, 1)
        }

    def calculate_percentile(value: float, all_values: List[float]) -> int:
        """Calculate percentile ranking"""
        if not all_values:
            return 50
        sorted_values = sorted(all_values)
        count_below = sum(1 for v in sorted_values if v < value)
        return int((count_below / len(sorted_values)) * 100)

    @router.get("/stats", response_model=StatsResponse)
    async def get_statistics():
        state = await get_state()
        iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", 1).to_list(100)
        
        quality_data = []
        cost_data = []
        
        for it in iterations:
            for field in ['started_at', 'completed_at', 'created_at']:
                if isinstance(it.get(field), str):
                    it[field] = datetime.fromisoformat(it[field])
            
            quality_data.append({
                "iteration": it['iteration_number'],
                "quality": it.get('avg_quality', 0)
            })
            cost_data.append({
                "iteration": it['iteration_number'],
                "estimated": round(state.total_cost_estimated / max(state.current_iteration, 1), 4),
                "real": it.get('total_cost', 0)
            })
        
        approved = await db.petitions.count_documents({"is_approved": True})
        cached = await db.petitions.count_documents({"is_cached": True})
        
        return StatsResponse(
            total_petitions=state.total_petitions,
            unique_petitions=state.unique_petitions,
            processed_petitions=state.processed_petitions,
            cached_responses=cached,
            current_iteration=state.current_iteration,
            avg_quality=quality_data[-1]['quality'] if quality_data else 0,
            total_cost_estimated=state.total_cost_estimated,
            total_cost_real=state.total_cost_real,
            status=state.status,
            iterations=[dict(it) for it in iterations],
            quality_by_iteration=quality_data,
            cost_by_iteration=cost_data
        )

    @router.get("/metrics/quality")
    async def get_quality_metrics():
        """Get detailed quality metrics for analysis"""
        score_ranges = [
            {"range": "Excelente (4.5-5.0)", "min": 4.5, "max": 5.0},
            {"range": "Muy Bueno (4.0-4.4)", "min": 4.0, "max": 4.4},
            {"range": "Aceptable (3.0-3.9)", "min": 3.0, "max": 3.9},
            {"range": "Deficiente (2.0-2.9)", "min": 2.0, "max": 2.9},
            {"range": "Inaceptable (0-1.9)", "min": 0, "max": 1.9},
        ]
        
        distribution = []
        for sr in score_ranges:
            count = await db.petitions.count_documents({
                "human_score": {"$gte": sr["min"], "$lte": sr["max"]}
            })
            distribution.append({"range": sr["range"], "count": count})
        
        iterations = await db.iterations.find({}, {"_id": 0}).sort("iteration_number", 1).to_list(100)
        approval_rates = []
        
        for it in iterations:
            total_in_iter = await db.petitions.count_documents({"iteration_generated": it["iteration_number"]})
            approved_in_iter = await db.petitions.count_documents({
                "iteration_generated": it["iteration_number"],
                "is_approved": True
            })
            rate = (approved_in_iter / total_in_iter * 100) if total_in_iter > 0 else 0
            approval_rates.append({
                "iteration": it["iteration_number"],
                "total": total_in_iter,
                "approved": approved_in_iter,
                "rate": round(rate, 1)
            })
        
        total_cost = await db.petitions.aggregate([
            {"$group": {"_id": None, "total": {"$sum": "$cost"}}}
        ]).to_list(1)
        total_approved = await db.petitions.count_documents({"is_approved": True})
        cost_per_approved = (total_cost[0]["total"] / total_approved) if total_approved > 0 and total_cost else 0
        
        total_processed = await db.petitions.count_documents({"response": {"$ne": None}})
        cached_count = await db.petitions.count_documents({"is_cached": True})
        cache_rate = (cached_count / total_processed * 100) if total_processed > 0 else 0
        
        return {
            "score_distribution": distribution,
            "approval_rates_by_iteration": approval_rates,
            "cost_efficiency": {
                "total_cost": round(total_cost[0]["total"], 4) if total_cost else 0,
                "total_approved": total_approved,
                "cost_per_approved_response": round(cost_per_approved, 6)
            },
            "cache_efficiency": {
                "total_processed": total_processed,
                "cached_responses": cached_count,
                "cache_hit_rate": round(cache_rate, 1)
            }
        }

    @router.post("/test-rag")
    async def test_rag_query(request: TestRAGRequest):
        """Test endpoint to verify RAG retrieval and response generation"""
        question = request.question
        
        context, has_relevant_data, relevance_score = get_relevant_context(question, n_results=5)
        examples = await get_approved_examples(db)
        
        result = await generate_response_with_gemini(
            question=question,
            context=context,
            examples=examples,
            has_relevant_data=has_relevant_data
        )
        
        return {
            "question": question,
            "has_relevant_data": has_relevant_data,
            "relevance_score": round(relevance_score, 3),
            "context_length": len(context),
            "context_preview": context[:1000] + "..." if len(context) > 1000 else context,
            "response": result.get("response"),
            "model_used": result.get("model_used"),
            "no_training_data": result.get("no_training_data", False),
            "knowledge_base_count": knowledge_collection.count()
        }

    @router.get("/metrics/validators")
    async def get_all_validators_metrics(current_admin: Dict = Depends(get_current_admin)):
        """Get performance metrics for all validators (admin only)"""
        validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0}).to_list(100)
        
        metrics = []
        for validator in validators:
            validator_metrics = await calculate_validator_metrics(validator['id'])
            validator_metrics['validator_name'] = validator['name']
            validator_metrics['validator_email'] = validator['email']
            validator_metrics['is_active'] = validator.get('is_active', True)
            metrics.append(validator_metrics)
        
        metrics.sort(key=lambda x: x.get('productivity_score', 0), reverse=True)
        
        return {
            "validators": metrics,
            "total_validators": len(validators),
            "summary": {
                "total_validations": sum(m['total_validated'] for m in metrics),
                "avg_quality": round(sum(m['avg_score_given'] for m in metrics if m['total_validated'] > 0) / max(len([m for m in metrics if m['total_validated'] > 0]), 1), 2)
            }
        }

    @router.get("/metrics/my-performance")
    async def get_my_performance_metrics(current_user: Dict = Depends(get_current_user)):
        """Get performance metrics for the current validator"""
        metrics = await calculate_validator_metrics(current_user['id'])
        metrics['validator_name'] = current_user['name']
        
        all_validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0, "id": 1}).to_list(100)
        all_metrics = []
        for v in all_validators:
            vm = await calculate_validator_metrics(v['id'])
            if vm['total_validated'] > 0:
                all_metrics.append(vm)
        
        if all_metrics:
            avg_validated = sum(m['total_validated'] for m in all_metrics) / len(all_metrics)
            avg_score = sum(m['avg_score_given'] for m in all_metrics) / len(all_metrics)
            avg_productivity = sum(m['productivity_score'] for m in all_metrics) / len(all_metrics)
            
            metrics['comparison'] = {
                "your_validated": metrics['total_validated'],
                "avg_validated": round(avg_validated, 1),
                "your_avg_score": metrics['avg_score_given'],
                "team_avg_score": round(avg_score, 2),
                "your_productivity": metrics['productivity_score'],
                "team_avg_productivity": round(avg_productivity, 1),
                "percentile": calculate_percentile(metrics['productivity_score'], [m['productivity_score'] for m in all_metrics])
            }
        
        return metrics

    @router.get("/comparison/human-vs-ai")
    async def get_human_vs_ai_comparison(current_user: Dict = Depends(get_current_user)):
        """Get comparison data between human and AI scores for scatter plot"""
        petitions = await db.petitions.find(
            {"human_score": {"$ne": None}, "ai_score": {"$ne": None}},
            {"_id": 0, "id": 1, "question": 1, "human_score": 1, "ai_score": 1, 
             "iteration_generated": 1, "ai_evaluation": 1}
        ).to_list(10000)
        
        if not petitions:
            return {
                "scatter_data": [],
                "statistics": {
                    "total_compared": 0,
                    "correlation": 0,
                    "avg_discrepancy": 0,
                    "agreement_rate": 0
                },
                "outliers": [],
                "by_iteration": []
            }
        
        scatter_data = []
        discrepancies = []
        agreements = 0
        
        for p in petitions:
            human = p['human_score']
            ai = p['ai_score']
            discrepancy = abs(human - ai)
            discrepancies.append(discrepancy)
            
            if discrepancy <= 1:
                agreements += 1
            
            scatter_data.append({
                "id": p['id'],
                "human_score": human,
                "ai_score": ai,
                "discrepancy": round(discrepancy, 2),
                "iteration": p.get('iteration_generated', 0),
                "question_preview": p['question'][:100] + "..." if len(p['question']) > 100 else p['question']
            })
        
        human_scores = [p['human_score'] for p in petitions]
        ai_scores = [p['ai_score'] for p in petitions]
        
        n = len(human_scores)
        if n > 1:
            mean_h = sum(human_scores) / n
            mean_a = sum(ai_scores) / n
            
            numerator = sum((h - mean_h) * (a - mean_a) for h, a in zip(human_scores, ai_scores))
            denom_h = sum((h - mean_h) ** 2 for h in human_scores) ** 0.5
            denom_a = sum((a - mean_a) ** 2 for a in ai_scores) ** 0.5
            
            correlation = numerator / (denom_h * denom_a) if denom_h * denom_a != 0 else 0
        else:
            correlation = 0
        
        outliers = sorted(
            [p for p in scatter_data if p['discrepancy'] > 2],
            key=lambda x: x['discrepancy'],
            reverse=True
        )[:10]
        
        iterations = {}
        for p in scatter_data:
            iter_num = p['iteration']
            if iter_num not in iterations:
                iterations[iter_num] = {'human': [], 'ai': [], 'discrepancies': []}
            iterations[iter_num]['human'].append(p['human_score'])
            iterations[iter_num]['ai'].append(p['ai_score'])
            iterations[iter_num]['discrepancies'].append(p['discrepancy'])
        
        by_iteration = []
        for iter_num, data in sorted(iterations.items()):
            by_iteration.append({
                "iteration": iter_num,
                "count": len(data['human']),
                "avg_human": round(sum(data['human']) / len(data['human']), 2),
                "avg_ai": round(sum(data['ai']) / len(data['ai']), 2),
                "avg_discrepancy": round(sum(data['discrepancies']) / len(data['discrepancies']), 2)
            })
        
        return {
            "scatter_data": scatter_data,
            "statistics": {
                "total_compared": len(petitions),
                "correlation": round(correlation, 3),
                "avg_discrepancy": round(sum(discrepancies) / len(discrepancies), 2),
                "agreement_rate": round((agreements / len(petitions)) * 100, 1),
                "avg_human_score": round(sum(human_scores) / n, 2),
                "avg_ai_score": round(sum(ai_scores) / n, 2)
            },
            "outliers": outliers,
            "by_iteration": by_iteration
        }

    @router.get("/export/metrics/excel")
    async def export_metrics_excel(current_admin: Dict = Depends(get_current_admin)):
        """Export metrics data to Excel file"""
        import xlsxwriter
        
        validators = await db.users.find({"role": UserRole.VALIDATOR}, {"_id": 0}).to_list(100)
        
        metrics = []
        for validator in validators:
            validator_metrics = await calculate_validator_metrics(validator['id'])
            validator_metrics['validator_name'] = validator['name']
            validator_metrics['validator_email'] = validator['email']
            metrics.append(validator_metrics)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = DATA_OUTPUT_DIR / f"metricas_validadores_{timestamp}.xlsx"
        
        workbook = xlsxwriter.Workbook(str(output_path))
        
        header_format = workbook.add_format({'bold': True, 'bg_color': '#4F81BD', 'font_color': 'white'})
        number_format = workbook.add_format({'num_format': '0.00'})
        
        worksheet = workbook.add_worksheet('Métricas Validadores')
        
        headers = ['Nombre', 'Email', 'Total Validado', 'Promedio Score', 'Tasa Aprobación %', 'Score Productividad']
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        for row, m in enumerate(metrics, start=1):
            worksheet.write(row, 0, m['validator_name'])
            worksheet.write(row, 1, m.get('validator_email', ''))
            worksheet.write(row, 2, m['total_validated'])
            worksheet.write(row, 3, m['avg_score_given'], number_format)
            worksheet.write(row, 4, m.get('approval_rate', 0), number_format)
            worksheet.write(row, 5, m['productivity_score'], number_format)
        
        for col, header in enumerate(headers):
            worksheet.set_column(col, col, max(len(header) + 2, 15))
        
        workbook.close()
        
        return FileResponse(
            path=str(output_path),
            filename=f"metricas_validadores_{timestamp}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    
    return router
