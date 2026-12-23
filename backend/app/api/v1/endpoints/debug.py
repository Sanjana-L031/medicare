"""
Debug endpoints for troubleshooting
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from ....core.dependencies import get_current_user
from ....core.database import get_database

router = APIRouter()

@router.get("/reports-data", response_model=Dict[str, Any])
async def get_reports_debug_data(current_user: dict = Depends(get_current_user)):
    """
    Debug endpoint to see what data is extracted from your reports
    """
    try:
        db = get_database()
        # Get all reports for user
        reports = list(await db.medical_reports.find(
            {"user_id": current_user["_id"]},
            {"_id": 0, "file_path": 0}
        ).sort("uploaded_at", -1).to_list(length=100))
        
        # Analyze parameters
        all_parameters = {}
        reports_with_params = 0
        total_params = 0
        
        for report in reports:
            if report.get("parameters") and isinstance(report.get("parameters"), list):
                reports_with_params += 1
                for param in report["parameters"]:
                    test_name = param.get("test_name", "Unknown")
                    if test_name not in all_parameters:
                        all_parameters[test_name] = []
                    all_parameters[test_name].append({
                        "value": param.get("value"),
                        "unit": param.get("unit"),
                        "date": report.get("report_date") or report.get("uploaded_at"),
                        "status": param.get("status")
                    })
                    total_params += 1
        
        # Find trendable parameters (2+ occurrences with numeric values)
        trendable = {}
        for param_name, values in all_parameters.items():
            numeric_values = [v for v in values if v.get("value") and str(v["value"]).replace(".", "").replace("-", "").isdigit()]
            if len(numeric_values) >= 2:
                trendable[param_name] = numeric_values
        
        return {
            "total_reports": len(reports),
            "reports_with_parameters": reports_with_params,
            "total_parameters_extracted": total_params,
            "unique_parameter_types": len(all_parameters),
            "trendable_parameters": len(trendable),
            "parameter_summary": {
                name: {
                    "count": len(values),
                    "values": values
                }
                for name, values in all_parameters.items()
            },
            "trendable_details": trendable,
            "reports_overview": [
                {
                    "report_type": r.get("report_type"),
                    "report_date": r.get("report_date"),
                    "uploaded_at": r.get("uploaded_at"),
                    "status": r.get("status"),
                    "parameters_count": len(r.get("parameters", [])),
                    "parameter_names": [p.get("test_name") for p in r.get("parameters", [])] if r.get("parameters") else []
                }
                for r in reports
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trends-check", response_model=Dict[str, Any])
async def check_trends_availability(current_user: dict = Depends(get_current_user)):
    """
    Quick check to see if trends should be showing
    """
    try:
        db = get_database()
        reports = list(await db.medical_reports.find(
            {"user_id": current_user["_id"]},
            {"parameters": 1, "report_date": 1, "uploaded_at": 1, "status": 1}
        ).sort("uploaded_at", -1).to_list(length=100))
        
        # Check for trendable parameters
        param_counts = {}
        for report in reports:
            if report.get("parameters"):
                for param in report["parameters"]:
                    name = param.get("test_name")
                    value = param.get("value")
                    # Check if numeric
                    try:
                        float(str(value))
                        is_numeric = True
                    except:
                        is_numeric = False
                    
                    if name and is_numeric:
                        if name not in param_counts:
                            param_counts[name] = 0
                        param_counts[name] += 1
        
        trendable = {k: v for k, v in param_counts.items() if v >= 2}
        
        return {
            "should_show_trends": len(trendable) > 0,
            "total_reports": len(reports),
            "reports_with_parameters": sum(1 for r in reports if r.get("parameters")),
            "trendable_parameters": trendable,
            "recommendation": (
                "Trends should be visible!" if len(trendable) > 0 
                else "Upload more reports with numeric test values (CBC, blood sugar, etc.)"
            )
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
