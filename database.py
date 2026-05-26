import sqlite3
import os
import csv
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "expenses.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            merchant TEXT,
            type TEXT DEFAULT '支出',
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            UNIQUE(date, amount, merchant, description)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_date ON expenses(date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_category ON expenses(category)")
    conn.commit()
    conn.close()


def insert_expenses(records: list[dict]) -> int:
    conn = get_connection()
    inserted = 0
    for r in records:
        try:
            conn.execute(
                """INSERT OR IGNORE INTO expenses
                   (date, category, amount, description, merchant, type)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (r["date"], r["category"], r["amount"],
                 r.get("description", ""), r.get("merchant", ""), r.get("type", "支出"))
            )
            if conn.total_changes:
                inserted += 1
        except sqlite3.IntegrityError:
            pass
    conn.commit()
    total = conn.total_changes
    conn.close()
    return inserted


def query_expenses(year_month: str = None, category: str = None,
                   date_from: str = None, date_to: str = None,
                   expense_type: str = None) -> list[dict]:
    conn = get_connection()
    sql = "SELECT * FROM expenses WHERE 1=1"
    params = []
    if year_month:
        sql += " AND date LIKE ?"
        params.append(f"{year_month}%")
    if category:
        sql += " AND category = ?"
        params.append(category)
    if date_from:
        sql += " AND date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND date <= ?"
        params.append(date_to)
    if expense_type:
        sql += " AND type = ?"
        params.append(expense_type)
    sql += " ORDER BY date DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_monthly_summary(year_month: str) -> dict:
    conn = get_connection()
    row = conn.execute("""
        SELECT
            COUNT(*) as count,
            COALESCE(SUM(CASE WHEN type='支出' THEN amount ELSE 0 END), 0) as total_expense,
            COALESCE(SUM(CASE WHEN type='收入' THEN amount ELSE 0 END), 0) as total_income
        FROM expenses WHERE date LIKE ?
    """, (f"{year_month}%",)).fetchone()
    conn.close()
    days = 30
    return {
        "count": row["count"],
        "total_expense": round(row["total_expense"], 2),
        "total_income": round(row["total_income"], 2),
        "daily_avg": round(row["total_expense"] / days, 2) if row["total_expense"] else 0,
    }


def get_category_summary(year_month: str) -> list[dict]:
    conn = get_connection()
    rows = conn.execute("""
        SELECT category, SUM(amount) as total, COUNT(*) as count
        FROM expenses
        WHERE date LIKE ? AND type = '支出'
        GROUP BY category
        ORDER BY total DESC
    """, (f"{year_month}%",)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_daily_trend(year_month: str) -> list[dict]:
    conn = get_connection()
    rows = conn.execute("""
        SELECT substr(date, 9, 2) as day, SUM(amount) as total
        FROM expenses
        WHERE date LIKE ? AND type = '支出'
        GROUP BY day ORDER BY day
    """, (f"{year_month}%",)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_categories() -> list[str]:
    conn = get_connection()
    rows = conn.execute("SELECT DISTINCT category FROM expenses ORDER BY category").fetchall()
    conn.close()
    return [r["category"] for r in rows]


def get_available_months() -> list[str]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT substr(date, 1, 7) as ym FROM expenses ORDER BY ym DESC"
    ).fetchall()
    conn.close()
    return [r["ym"] for r in rows]


def delete_expense(expense_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()


def export_to_csv(file_path: str, year_month: str = None):
    records = query_expenses(year_month=year_month)
    with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["日期", "分类", "金额", "描述", "商户", "类型"])
        for r in records:
            writer.writerow([r["date"], r["category"], r["amount"],
                             r["description"], r["merchant"], r["type"]])


def export_to_excel(file_path: str, year_month: str = None):
    import pandas as pd
    records = query_expenses(year_month=year_month)
    df = pd.DataFrame(records)
    if not df.empty:
        df = df[["date", "category", "amount", "description", "merchant", "type"]]
        df.columns = ["日期", "分类", "金额", "描述", "商户", "类型"]
    df.to_excel(file_path, index=False, engine="openpyxl")
