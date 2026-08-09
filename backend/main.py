"""
FastAPI application for SmartKharch.
"""
import os
import logging
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from . import categories
from . import excel_manager
from . import csv_parser
from . import ai_analyzer
from . import sms_parser

# Load .env from project root
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="SmartKharch API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/categories")
def get_categories():
    return categories.get_all_categories()

@app.get("/api/months")
def get_months():
    months = excel_manager.get_available_months()
    return [m for m in months if m != "Sheet"]

@app.post("/api/expense")
def add_expense(data: dict):
    try:
        row_id = excel_manager.add_expense(data)
        return {"success": True, "id": row_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/expenses")
def get_expenses(month: str = Query(...), year: str = Query(...)):
    try:
        return excel_manager.get_expenses(month, year)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/expense/{row_id}")
def update_expense(row_id: str, data: dict, month: str = Query(...), year: str = Query(...)):
    if excel_manager.update_expense(month, year, row_id, data):
        return {"success": True}
    raise HTTPException(status_code=404, detail="Expense not found")

@app.delete("/api/expense/{row_id}")
def delete_expense(row_id: str, month: str = Query(...), year: str = Query(...)):
    if excel_manager.delete_expense(month, year, row_id):
        return {"success": True}
    raise HTTPException(status_code=404, detail="Expense not found")

@app.post("/api/import-csv")
async def import_csv(file: UploadFile = File(...)):
    try:
        content = await file.read()
        transactions = csv_parser.parse_bank_csv(content)
        return {"success": True, "transactions": transactions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summary")
def get_summary(month: str = Query(...), year: str = Query(...)):
    return excel_manager.get_monthly_summary(month, year)

@app.post("/api/analyze")
def analyze_expenses(data: dict):
    month = data.get('month')
    year = data.get('year')
    prev_month = data.get('prev_month')
    prev_year = data.get('prev_year')
    
    if not month or not year:
        raise HTTPException(status_code=400, detail="month and year required")
        
    summary = excel_manager.get_monthly_summary(month, year)
    
    prev_summary = None
    if prev_month and prev_year:
        prev_summary = excel_manager.get_monthly_summary(prev_month, prev_year)
        
    ai_input = {k: {"total": v} for k, v in summary.items()}
    ai_prev_input = {k: {"total": v} for k, v in prev_summary.items()} if prev_summary else None
    
    analysis = ai_analyzer.analyze_expenses(ai_input, ai_prev_input)
    return analysis

@app.get("/api/download")
def download_excel():
    excel_path = excel_manager.EXCEL_FILE
    if os.path.exists(excel_path):
        return FileResponse(excel_path, filename="expenses.xlsx")
    raise HTTPException(status_code=404, detail="No data available")

@app.post("/api/sms/parse-raw")
def parse_raw_sms(data: dict):
    sms_text = data.get("sms_text", "")
    parsed = sms_parser.parse_bank_sms(sms_text)
    if not parsed:
        return {"success": False, "reason": "Not a debit transaction or contains OTP"}
    return {"success": True, "data": parsed}

@app.post("/api/sms/auto-log")
def auto_log_sms_expense(data: dict):
    """
    Called by Android Background Listener when user approves or enters reason.
    Auto-logs to Excel file.
    """
    try:
        row_id = excel_manager.add_expense(data)
        return {"success": True, "id": row_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve frontend statically if it exists
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend')
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
