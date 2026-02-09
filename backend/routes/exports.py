"""Export and Reports routes for SABIA API"""

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from typing import Dict
from datetime import datetime, timezone
import pandas as pd
import hashlib
import uuid
import logging

router = APIRouter(tags=["Exports & Reports"])
logger = logging.getLogger(__name__)


def setup_export_routes(db, get_current_admin, DATA_OUTPUT_DIR):
    """Setup export routes with dependencies"""

    async def generate_no_data_report(iteration_number: int) -> Dict:
        """Generate report of unique questions without training data"""
        no_data_petitions = await db.petitions.find(
            {
                "iteration_generated": iteration_number,
                "$or": [
                    {"no_training_data": True},
                    {"response": "Sin Datos de entrenamiento"}
                ]
            },
            {"_id": 0, "id": 1, "question": 1, "question_hash": 1}
        ).to_list(10000)
        
        unique_questions = {}
        for p in no_data_petitions:
            q_hash = p.get('question_hash', hashlib.md5(p['question'].encode()).hexdigest())
            if q_hash not in unique_questions:
                unique_questions[q_hash] = {
                    "question": p['question'],
                    "hash": q_hash,
                    "count": 1
                }
            else:
                unique_questions[q_hash]['count'] += 1
        
        unique_list = list(unique_questions.values())
        
        report_doc = {
            "id": str(uuid.uuid4()),
            "iteration_number": iteration_number,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_without_data": len(no_data_petitions),
            "unique_questions_count": len(unique_list),
            "questions": unique_list
        }
        
        await db.no_data_reports.insert_one(report_doc)
        
        if unique_list:
            df = pd.DataFrame([{
                "pregunta": q['question'],
                "frecuencia": q['count']
            } for q in unique_list])
            
            output_path = DATA_OUTPUT_DIR / f"preguntas_sin_datos_iter_{iteration_number}.xlsx"
            df.to_excel(output_path, index=False)
            
            logger.info(f"Generated no-data report for iteration {iteration_number}: {len(unique_list)} unique questions")
        
        return {
            "count": len(unique_list),
            "total": len(no_data_petitions),
            "report_id": report_doc['id']
        }

    @router.get("/export/{iteration_number}")
    async def export_iteration(iteration_number: int):
        """Export iteration results to Excel"""
        petitions = await db.petitions.find(
            {"iteration_generated": iteration_number},
            {"_id": 0}
        ).to_list(10000)
        
        if not petitions:
            raise HTTPException(status_code=404, detail="No hay datos para exportar")
        
        df = pd.DataFrame(petitions)
        output_path = DATA_OUTPUT_DIR / f"salida_iteracion_{iteration_number}.xlsx"
        df.to_excel(output_path, index=False)
        
        return FileResponse(
            path=str(output_path),
            filename=f"salida_iteracion_{iteration_number}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @router.get("/export-all")
    async def export_all():
        """Export all petitions to Excel"""
        petitions = await db.petitions.find({}, {"_id": 0}).to_list(100000)
        
        if not petitions:
            raise HTTPException(status_code=404, detail="No hay datos para exportar")
        
        df = pd.DataFrame(petitions)
        output_path = DATA_OUTPUT_DIR / "resultados_completos.xlsx"
        df.to_excel(output_path, index=False)
        
        return FileResponse(
            path=str(output_path),
            filename="resultados_completos.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @router.get("/export-final")
    async def export_final_results():
        """Export final results with 3 additional columns"""
        petitions = await db.petitions.find({}, {"_id": 0}).to_list(100000)
        
        if not petitions:
            raise HTTPException(status_code=404, detail="No hay datos para exportar")
        
        export_data = []
        for p in petitions:
            row = {
                "pregunta": p.get("question", ""),
                "respuesta": p.get("response", ""),
                "calificacion_ia": p.get("ai_score", None),
                "calificacion_humana": p.get("human_score", None),
            }
            
            for key in ["categoria", "tema", "subtema", "fecha_radicacion", "radicado"]:
                if key in p:
                    row[key] = p[key]
            
            export_data.append(row)
        
        df = pd.DataFrame(export_data)
        
        original_cols = [c for c in df.columns if c not in ["respuesta", "calificacion_ia", "calificacion_humana"]]
        ordered_cols = original_cols + ["respuesta", "calificacion_ia", "calificacion_humana"]
        df = df[ordered_cols]
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = DATA_OUTPUT_DIR / f"resultados_finales_{timestamp}.xlsx"
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Resultados')
            
            worksheet = writer.sheets['Resultados']
            for idx, col in enumerate(df.columns):
                try:
                    col_data_max = df[col].astype(str).map(len).max() if len(df) > 0 else 0
                    if pd.isna(col_data_max):
                        col_data_max = 0
                    max_length = max(int(col_data_max), len(str(col)))
                except:
                    max_length = len(str(col))
                
                adjusted_width = min(max_length + 2, 80)
                col_letter = chr(65 + idx) if idx < 26 else chr(65 + idx // 26 - 1) + chr(65 + idx % 26)
                worksheet.column_dimensions[col_letter].width = adjusted_width
        
        return FileResponse(
            path=str(output_path),
            filename=f"resultados_finales_{timestamp}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @router.get("/reports/no-data/{iteration_number}")
    async def get_no_data_report(iteration_number: int):
        """Get report of questions without training data for iteration"""
        report = await db.no_data_reports.find_one(
            {"iteration_number": iteration_number},
            {"_id": 0}
        )
        
        if not report:
            report_result = await generate_no_data_report(iteration_number)
            report = await db.no_data_reports.find_one(
                {"iteration_number": iteration_number},
                {"_id": 0}
            )
        
        if not report:
            raise HTTPException(status_code=404, detail="No hay reporte disponible para esta iteración")
        
        return report

    @router.get("/reports/no-data/{iteration_number}/download")
    async def download_no_data_report(iteration_number: int):
        """Download Excel report of questions without training data"""
        output_path = DATA_OUTPUT_DIR / f"preguntas_sin_datos_iter_{iteration_number}.xlsx"
        
        if not output_path.exists():
            await generate_no_data_report(iteration_number)
        
        if not output_path.exists():
            raise HTTPException(status_code=404, detail="No hay preguntas sin datos de entrenamiento en esta iteración")
        
        return FileResponse(
            path=str(output_path),
            filename=f"preguntas_sin_datos_iteracion_{iteration_number}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @router.get("/reports/no-data-summary")
    async def get_all_no_data_summary():
        """Get summary of all questions without training data"""
        no_data_petitions = await db.petitions.find(
            {
                "$or": [
                    {"no_training_data": True},
                    {"response": "Sin Datos de entrenamiento"}
                ]
            },
            {"_id": 0, "question": 1, "question_hash": 1, "iteration_generated": 1}
        ).to_list(100000)
        
        unique_questions = {}
        for p in no_data_petitions:
            q_hash = p.get('question_hash', hashlib.md5(p['question'].encode()).hexdigest())
            if q_hash not in unique_questions:
                unique_questions[q_hash] = {
                    "question": p['question'],
                    "count": 1,
                    "iterations": [p.get('iteration_generated', 0)]
                }
            else:
                unique_questions[q_hash]['count'] += 1
                if p.get('iteration_generated') not in unique_questions[q_hash]['iterations']:
                    unique_questions[q_hash]['iterations'].append(p.get('iteration_generated', 0))
        
        sorted_questions = sorted(unique_questions.values(), key=lambda x: x['count'], reverse=True)
        
        return {
            "total_without_data": len(no_data_petitions),
            "unique_questions_count": len(sorted_questions),
            "top_questions": sorted_questions[:50],
            "questions": sorted_questions
        }

    @router.get("/reports/no-data-summary/download")
    async def download_all_no_data_report():
        """Download Excel report of ALL unique questions without training data"""
        summary_response = await get_all_no_data_summary()
        
        if not summary_response['questions']:
            raise HTTPException(status_code=404, detail="No hay preguntas sin datos de entrenamiento")
        
        df = pd.DataFrame([{
            "pregunta": q['question'],
            "frecuencia": q['count'],
            "iteraciones": ", ".join(map(str, q['iterations']))
        } for q in summary_response['questions']])
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = DATA_OUTPUT_DIR / f"todas_preguntas_sin_datos_{timestamp}.xlsx"
        df.to_excel(output_path, index=False)
        
        return FileResponse(
            path=str(output_path),
            filename=f"preguntas_sin_datos_todas_{timestamp}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    @router.get("/export/no-data-summary")
    async def export_no_data_summary():
        """Export no-data summary to Excel (alias endpoint)"""
        return await download_all_no_data_report()
    
    return router, generate_no_data_report
