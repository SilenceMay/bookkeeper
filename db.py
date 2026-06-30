"""数据库层 — SQLite 初始化、建表、预设分类、CRUD 操作"""

import sqlite3
import os
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bookkeeper.db")

# ── 预设分类 ────────────────────────────────────────────
DEFAULT_CATEGORIES = {
    "income":  ["工资", "奖金", "投资", "兼职", "其他收入"],
    "expense": ["餐饮", "交通", "购物", "住房", "娱乐", "医疗", "教育", "通讯", "其他支出"],
}


def get_connection():
    """获取数据库连接，启用外键"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库：建表 + 插入预设分类"""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            sort_order INTEGER DEFAULT 0,
            is_default INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL CHECK(amount > 0),
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            category_id INTEGER,
            date TEXT NOT NULL,
            note TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL UNIQUE,
            amount REAL NOT NULL CHECK(amount >= 0)
        );
    """)

    # 插入预设分类（仅当 categories 表为空时）
    count = cursor.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if count == 0:
        for idx, name in enumerate(DEFAULT_CATEGORIES["income"]):
            cursor.execute(
                "INSERT INTO categories (name, type, sort_order, is_default) VALUES (?, 'income', ?, 1)",
                (name, idx),
            )
        for idx, name in enumerate(DEFAULT_CATEGORIES["expense"]):
            cursor.execute(
                "INSERT INTO categories (name, type, sort_order, is_default) VALUES (?, 'expense', ?, 1)",
                (name, idx),
            )

    conn.commit()
    conn.close()


# ══════════════════════════════════════════════════════════
#  分类 CRUD
# ══════════════════════════════════════════════════════════

def get_categories(cat_type=None):
    """获取分类列表，可按 type 筛选"""
    conn = get_connection()
    if cat_type:
        rows = conn.execute(
            "SELECT * FROM categories WHERE type = ? ORDER BY sort_order", (cat_type,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM categories ORDER BY type, sort_order"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_category(name, cat_type):
    """添加自定义分类，返回新分类的 dict"""
    conn = get_connection()
    cursor = conn.execute(
        "SELECT MAX(sort_order) FROM categories WHERE type = ?", (cat_type,)
    )
    max_order = cursor.fetchone()[0] or 0
    cursor.execute(
        "INSERT INTO categories (name, type, sort_order, is_default) VALUES (?, ?, ?, 0)",
        (name.strip(), cat_type, max_order + 1),
    )
    conn.commit()
    cat_id = cursor.lastrowid
    row = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,)).fetchone()
    conn.close()
    return dict(row)


def delete_category(cat_id):
    """删除分类（只有非默认分类可删除），返回是否成功"""
    conn = get_connection()
    cat = conn.execute("SELECT * FROM categories WHERE id = ?", (cat_id,)).fetchone()
    if not cat or cat["is_default"]:
        conn.close()
        return False
    conn.execute("DELETE FROM categories WHERE id = ?", (cat_id,))
    conn.commit()
    conn.close()
    return True


# ══════════════════════════════════════════════════════════
#  交易 CRUD
# ══════════════════════════════════════════════════════════

def add_transaction(amount, trans_type, category_id, trans_date, note=""):
    """添加一条交易记录"""
    conn = get_connection()
    conn.execute(
        "INSERT INTO transactions (amount, type, category_id, date, note) VALUES (?, ?, ?, ?, ?)",
        (amount, trans_type, category_id, trans_date, note.strip()),
    )
    conn.commit()
    conn.close()


def get_transactions(start_date=None, end_date=None, trans_type=None, category_id=None,
                     limit=500, offset=0):
    """查询交易记录，支持多条件筛选"""
    conn = get_connection()
    sql = """
        SELECT t.*, c.name AS category_name
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        WHERE 1=1
    """
    params = []
    if start_date:
        sql += " AND t.date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND t.date <= ?"
        params.append(end_date)
    if trans_type:
        sql += " AND t.type = ?"
        params.append(trans_type)
    if category_id:
        sql += " AND t.category_id = ?"
        params.append(category_id)

    sql += " ORDER BY t.date DESC, t.id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_transaction(trans_id, amount, category_id, trans_date, note):
    """更新交易记录"""
    conn = get_connection()
    conn.execute(
        "UPDATE transactions SET amount=?, category_id=?, date=?, note=? WHERE id=?",
        (amount, category_id, trans_date, note.strip(), trans_id),
    )
    conn.commit()
    conn.close()


def delete_transaction(trans_id):
    """删除交易记录"""
    conn = get_connection()
    conn.execute("DELETE FROM transactions WHERE id = ?", (trans_id,))
    conn.commit()
    conn.close()


# ══════════════════════════════════════════════════════════
#  统计查询
# ══════════════════════════════════════════════════════════

def get_monthly_summary(year, month):
    """获取某月的收支汇总"""
    month_str = f"{year}-{month:02d}"
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.type, c.name AS category_name, SUM(t.amount) AS total
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        WHERE strftime('%Y-%m', t.date) = ?
        GROUP BY t.type, t.category_id
        ORDER BY t.type, total DESC
    """, (month_str,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_monthly_totals(year, month):
    """获取某月收入/支出总额"""
    month_str = f"{year}-{month:02d}"
    conn = get_connection()
    income = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='income' AND strftime('%Y-%m', date)=?",
        (month_str,),
    ).fetchone()[0]
    expense = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='expense' AND strftime('%Y-%m', date)=?",
        (month_str,),
    ).fetchone()[0]
    conn.close()
    return income, expense


def get_year_monthly_totals(year):
    """获取某年每个月的收支总额，返回 [{month, income, expense}, ...]"""
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            CAST(strftime('%m', date) AS INTEGER) AS month,
            SUM(CASE WHEN type='income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) AS expense
        FROM transactions
        WHERE strftime('%Y', date) = ?
        GROUP BY month
        ORDER BY month
    """, (str(year),)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ══════════════════════════════════════════════════════════
#  预算 CRUD
# ══════════════════════════════════════════════════════════

def get_budget(month_str):
    """获取某月预算金额，无则返回 None"""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM budgets WHERE month = ?", (month_str,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def set_budget(month_str, amount):
    """设置或更新某月预算"""
    conn = get_connection()
    existing = conn.execute(
        "SELECT id FROM budgets WHERE month = ?", (month_str,)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE budgets SET amount = ? WHERE month = ?", (amount, month_str)
        )
    else:
        conn.execute(
            "INSERT INTO budgets (month, amount) VALUES (?, ?)", (month_str, amount)
        )
    conn.commit()
    conn.close()


def get_budget_progress(month_str):
    """获取当月预算执行情况：{budget_amount, spent, percent, by_category: [{name, total}]}"""
    conn = get_connection()
    budget = conn.execute(
        "SELECT amount FROM budgets WHERE month = ?", (month_str,)
    ).fetchone()
    budget_amount = budget["amount"] if budget else 0

    spent = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE type='expense' AND strftime('%Y-%m', date)=?",
        (month_str,),
    ).fetchone()[0]

    by_cat = conn.execute("""
        SELECT c.name, COALESCE(SUM(t.amount), 0) AS total
        FROM categories c
        LEFT JOIN transactions t ON t.category_id = c.id AND t.type='expense' AND strftime('%Y-%m', t.date)=?
        WHERE c.type = 'expense'
        GROUP BY c.id
        ORDER BY total DESC
    """, (month_str,)).fetchall()

    conn.close()
    percent = round(spent / budget_amount * 100, 1) if budget_amount > 0 else 0
    return {
        "budget_amount": budget_amount,
        "spent": spent,
        "percent": percent,
        "by_category": [dict(r) for r in by_cat],
    }
