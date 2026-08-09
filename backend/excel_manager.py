"""
Excel CRUD operations for SmartKharch.
"""
import os
import threading
from typing import List, Dict, Any
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

EXCEL_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'expenses.xlsx')
LOCK = threading.Lock()

HEADERS = ["ID", "Date", "Time", "Amount (₹)", "Payee/To", "Category", "Reason/Note", "Payment Mode"]

def _ensure_workbook():
    if not os.path.exists(os.path.dirname(EXCEL_FILE)):
        os.makedirs(os.path.dirname(EXCEL_FILE))
    
    if not os.path.exists(EXCEL_FILE):
        wb = Workbook()
        # Keep default sheet — it will be alongside month sheets
        wb.save(EXCEL_FILE)
        wb.close()

def _format_headers(sheet):
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
    
    for col_num, header in enumerate(HEADERS, 1):
        cell = sheet.cell(row=1, column=col_num, value=header)
        cell.font = header_font
        cell.fill = header_fill
        
    for col_num, _ in enumerate(HEADERS, 1):
        sheet.column_dimensions[get_column_letter(col_num)].width = 15

def _get_sheet_name(month: str, year: str) -> str:
    # Assuming month is abbreviated like 'Aug'
    return f"{month.capitalize()[:3]}-{year}"

def add_expense(data: Dict[str, Any]) -> str:
    with LOCK:
        _ensure_workbook()
        wb = load_workbook(EXCEL_FILE)
        
        month = data.get('month', 'Jan')
        year = data.get('year', '2026')
        sheet_name = _get_sheet_name(month, year)
        
        if sheet_name not in wb.sheetnames:
            sheet = wb.create_sheet(title=sheet_name)
            _format_headers(sheet)
        else:
            sheet = wb[sheet_name]
            
        new_row_id = str(sheet.max_row)
        
        row_data = [
            new_row_id,
            data.get('Date', ''),
            data.get('Time', ''),
            data.get('Amount', 0),
            data.get('Payee', ''),
            data.get('Category', 'others'),
            data.get('Note', ''),
            data.get('PaymentMode', 'UPI')
        ]
        sheet.append(row_data)
        wb.save(EXCEL_FILE)
        return new_row_id

def get_expenses(month: str, year: str) -> List[Dict[str, Any]]:
    with LOCK:
        if not os.path.exists(EXCEL_FILE):
            return []
        wb = load_workbook(EXCEL_FILE, data_only=True)
        try:
            sheet_name = _get_sheet_name(month, year)
            if sheet_name not in wb.sheetnames:
                return []
                
            sheet = wb[sheet_name]
            expenses = []
            for row in sheet.iter_rows(min_row=2, values_only=True):
                if row[0] is None:
                    continue
                expenses.append({
                    "id": str(row[0]),
                    "Date": str(row[1]) if row[1] else "",
                    "Time": str(row[2]) if row[2] else "",
                    "Amount": float(row[3]) if row[3] else 0,
                    "Payee": str(row[4]) if row[4] else "",
                    "Category": str(row[5]) if row[5] else "others",
                    "Note": str(row[6]) if row[6] else "",
                    "PaymentMode": str(row[7]) if row[7] else "UPI"
                })
            return expenses
        finally:
            wb.close()

def update_expense(month: str, year: str, row_id: str, data: Dict[str, Any]) -> bool:
    with LOCK:
        if not os.path.exists(EXCEL_FILE):
            return False
        wb = load_workbook(EXCEL_FILE)
        sheet_name = _get_sheet_name(month, year)
        if sheet_name not in wb.sheetnames:
            return False
            
        sheet = wb[sheet_name]
        for row in sheet.iter_rows(min_row=2):
            if str(row[0].value) == str(row_id):
                row[1].value = data.get('Date', row[1].value)
                row[2].value = data.get('Time', row[2].value)
                row[3].value = data.get('Amount', row[3].value)
                row[4].value = data.get('Payee', row[4].value)
                row[5].value = data.get('Category', row[5].value)
                row[6].value = data.get('Note', row[6].value)
                row[7].value = data.get('PaymentMode', row[7].value)
                wb.save(EXCEL_FILE)
                return True
        return False

def delete_expense(month: str, year: str, row_id: str) -> bool:
    with LOCK:
        if not os.path.exists(EXCEL_FILE):
            return False
        wb = load_workbook(EXCEL_FILE)
        sheet_name = _get_sheet_name(month, year)
        if sheet_name not in wb.sheetnames:
            return False
            
        sheet = wb[sheet_name]
        for idx, row in enumerate(sheet.iter_rows(min_row=2), start=2):
            if str(row[0].value) == str(row_id):
                sheet.delete_rows(idx, 1)
                wb.save(EXCEL_FILE)
                return True
        return False

def get_monthly_summary(month: str, year: str) -> Dict[str, float]:
    expenses = get_expenses(month, year)
    summary = {}
    for exp in expenses:
        cat = exp.get("Category", "others")
        try:
            amt = float(exp.get("Amount", 0))
        except (ValueError, TypeError):
            amt = 0.0
        summary[cat] = summary.get(cat, 0.0) + amt
    return summary

def get_available_months() -> List[str]:
    with LOCK:
        if not os.path.exists(EXCEL_FILE):
            return []
        wb = load_workbook(EXCEL_FILE, read_only=True)
        try:
            return wb.sheetnames
        finally:
            wb.close()
