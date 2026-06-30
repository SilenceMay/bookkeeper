"""明细标签页 — 筛选、浏览、编辑、删除交易记录"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from bookkeeper.db import (
    get_transactions,
    get_categories,
    update_transaction,
    delete_transaction,
)


class TransactionTab:
    def __init__(self, notebook):
        self.frame = ttk.Frame(notebook)
        self._editing_id = None  # 当前正在编辑的记录 ID

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # ── 筛选栏 ──
        filter_frame = ttk.LabelFrame(self.frame, text="筛选条件", padding=10)
        filter_frame.pack(fill=tk.X, padx=20, pady=(15, 5))

        # 类型
        ttk.Label(filter_frame, text="类型：").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self._filter_type = ttk.Combobox(
            filter_frame, values=["全部", "支出", "收入"], state="readonly", width=8
        )
        self._filter_type.grid(row=0, column=1, sticky=tk.W, padx=(0, 15))
        self._filter_type.current(0)

        # 分类
        ttk.Label(filter_frame, text="分类：").grid(row=0, column=2, sticky=tk.W, padx=(0, 4))
        self._filter_category = ttk.Combobox(
            filter_frame, state="readonly", width=12
        )
        self._filter_category.grid(row=0, column=3, sticky=tk.W, padx=(0, 15))

        # 日期范围
        ttk.Label(filter_frame, text="从：").grid(row=0, column=4, sticky=tk.W, padx=(0, 4))
        self._filter_start = ttk.Entry(filter_frame, width=12)
        self._filter_start.grid(row=0, column=5, sticky=tk.W, padx=(0, 10))

        ttk.Label(filter_frame, text="到：").grid(row=0, column=6, sticky=tk.W, padx=(0, 4))
        self._filter_end = ttk.Entry(filter_frame, width=12)
        self._filter_end.grid(row=0, column=7, sticky=tk.W, padx=(0, 10))

        # 按钮
        ttk.Button(filter_frame, text="🔍 查询", command=self.refresh).grid(
            row=0, column=8, padx=4
        )
        ttk.Button(filter_frame, text="🔄 重置", command=self._reset_filter).grid(
            row=0, column=9, padx=4
        )
        ttk.Button(filter_frame, text="🗑 删除选中", command=self._delete_selected).grid(
            row=0, column=10, padx=(20, 4)
        )

        # ── 表格 ──
        table_frame = ttk.Frame(self.frame)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)

        columns = ("id", "date", "type", "category", "amount", "note")
        self._tree = ttk.Treeview(table_frame, columns=columns, show="headings")

        self._tree.heading("id", text="ID")
        self._tree.heading("date", text="日期")
        self._tree.heading("type", text="类型")
        self._tree.heading("category", text="分类")
        self._tree.heading("amount", text="金额")
        self._tree.heading("note", text="备注")

        self._tree.column("id", width=40, anchor=tk.CENTER)
        self._tree.column("date", width=100, anchor=tk.CENTER)
        self._tree.column("type", width=60, anchor=tk.CENTER)
        self._tree.column("category", width=100, anchor=tk.CENTER)
        self._tree.column("amount", width=120, anchor=tk.E)
        self._tree.column("note", width=180, anchor=tk.W)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 双击编辑
        self._tree.bind("<Double-1>", self._on_double_click)

        # ── 底部汇总 ──
        summary_frame = ttk.Frame(self.frame)
        summary_frame.pack(fill=tk.X, padx=20, pady=(5, 15))

        self._summary_income = ttk.Label(summary_frame, text="📥 收入合计：¥0.00", font=("", 11, "bold"))
        self._summary_income.pack(side=tk.LEFT, padx=(0, 20))

        self._summary_expense = ttk.Label(summary_frame, text="📤 支出合计：¥0.00", font=("", 11, "bold"))
        self._summary_expense.pack(side=tk.LEFT, padx=(0, 20))

        self._summary_balance = ttk.Label(summary_frame, text="💰 结余：¥0.00", font=("", 11, "bold"))
        self._summary_balance.pack(side=tk.LEFT)

    def _reset_filter(self):
        self._filter_type.current(0)
        self._filter_category.set("")
        self._filter_start.delete(0, tk.END)
        self._filter_end.delete(0, tk.END)
        self.refresh()

    def refresh(self):
        """根据筛选条件刷新列表和汇总"""
        # 解析筛选条件
        trans_type = None
        ft = self._filter_type.get()
        if ft == "支出":
            trans_type = "expense"
        elif ft == "收入":
            trans_type = "income"

        category_id = None
        cat_name = self._filter_category.get()
        if cat_name:
            # 查找分类 ID
            all_cats = get_categories()
            for c in all_cats:
                if c["name"] == cat_name:
                    category_id = c["id"]
                    break

        start_date = self._filter_start.get().strip() or None
        end_date = self._filter_end.get().strip() or None

        # 分类下拉选项（按筛选类型联动）
        cat_type = None
        if trans_type == "income":
            cat_type = "income"
        elif trans_type == "expense":
            cat_type = "expense"
        cats = get_categories(cat_type)
        cat_names = ["（全部）"] + [c["name"] for c in cats]
        current = self._filter_category.get()
        self._filter_category["values"] = cat_names
        if current in cat_names:
            self._filter_category.set(current)
        elif current == "":
            pass  # don't force-select
        else:
            self._filter_category.set("（全部）")

        # 查询
        rows = get_transactions(
            start_date=start_date,
            end_date=end_date,
            trans_type=trans_type,
            category_id=category_id,
            limit=2000,
        )

        # 更新表格
        self._tree.delete(*self._tree.get_children())
        total_income = 0.0
        total_expense = 0.0

        for r in rows:
            type_label = "📥收入" if r["type"] == "income" else "📤支出"
            self._tree.insert(
                "",
                tk.END,
                values=(
                    r["id"],
                    r["date"],
                    type_label,
                    r["category_name"] or "-",
                    f"¥{r['amount']:.2f}",
                    r["note"] or "",
                ),
            )
            if r["type"] == "income":
                total_income += r["amount"]
            else:
                total_expense += r["amount"]

        # 更新汇总
        self._summary_income.configure(text=f"📥 收入合计：¥{total_income:.2f}")
        self._summary_expense.configure(text=f"📤 支出合计：¥{total_expense:.2f}")
        balance = total_income - total_expense
        balance_color = "#27ae60" if balance >= 0 else "#e74c3c"
        self._summary_balance.configure(text=f"💰 结余：¥{balance:.2f}", foreground=balance_color)

    def _delete_selected(self):
        """删除选中的记录"""
        selection = self._tree.selection()
        if not selection:
            messagebox.showerror("操作错误", "请先选择一条记录")
            return

        if not messagebox.askyesno("确认删除", "确定要删除选中的记录吗？此操作不可撤销。"):
            return

        for item in selection:
            values = self._tree.item(item, "values")
            trans_id = int(values[0])
            delete_transaction(trans_id)

        self.refresh()

    def _on_double_click(self, event):
        """双击弹出编辑对话框"""
        selection = self._tree.selection()
        if not selection:
            return

        item = selection[0]
        values = self._tree.item(item, "values")
        trans_id = int(values[0])

        # 获取完整记录
        rows = get_transactions(limit=1)
        # 通过 ID 精确查找
        from bookkeeper.db import get_connection

        conn = get_connection()
        row = conn.execute(
            "SELECT t.*, c.name AS category_name FROM transactions t LEFT JOIN categories c ON t.category_id = c.id WHERE t.id = ?",
            (trans_id,),
        ).fetchone()
        conn.close()

        if not row:
            return

        record = dict(row)

        # 弹出编辑窗口
        self._edit_dialog(trans_id, record)

    def _edit_dialog(self, trans_id, record):
        """编辑记录的对话框"""
        dialog = tk.Toplevel(self.frame)
        dialog.title("编辑记录")
        dialog.geometry("420x300")
        dialog.resizable(False, False)
        dialog.transient(self.frame)
        dialog.grab_set()

        # 金额
        ttk.Label(dialog, text="金额 (¥)：", font=("", 11)).grid(
            row=0, column=0, sticky=tk.W, padx=15, pady=(15, 8)
        )
        amount_var = tk.StringVar(value=str(record["amount"]))
        ttk.Entry(dialog, textvariable=amount_var, font=("", 12), width=20).grid(
            row=0, column=1, padx=10, pady=(15, 8)
        )

        # 分类
        ttk.Label(dialog, text="分类：", font=("", 11)).grid(
            row=1, column=0, sticky=tk.W, padx=15, pady=8
        )
        cats = get_categories(record["type"])
        cat_names = [c["name"] for c in cats]
        cat_map = {c["name"]: c["id"] for c in cats}
        cat_var = tk.StringVar(value=record["category_name"] or "")
        cat_combo = ttk.Combobox(
            dialog, textvariable=cat_var, values=cat_names, state="readonly", font=("", 12), width=18
        )
        cat_combo.grid(row=1, column=1, padx=10, pady=8)

        # 日期
        ttk.Label(dialog, text="日期：", font=("", 11)).grid(
            row=2, column=0, sticky=tk.W, padx=15, pady=8
        )
        date_var = tk.StringVar(value=record["date"])
        ttk.Entry(dialog, textvariable=date_var, font=("", 12), width=20).grid(
            row=2, column=1, padx=10, pady=8
        )

        # 备注
        ttk.Label(dialog, text="备注：", font=("", 11)).grid(
            row=3, column=0, sticky=tk.W, padx=15, pady=8
        )
        note_var = tk.StringVar(value=record["note"] or "")
        ttk.Entry(dialog, textvariable=note_var, font=("", 12), width=20).grid(
            row=3, column=1, padx=10, pady=8
        )

        def save():
            try:
                amount = float(amount_var.get().strip())
                if amount <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("输入错误", "请输入有效的正数金额", parent=dialog)
                return

            cat_name = cat_var.get()
            if not cat_name or cat_name not in cat_map:
                messagebox.showerror("输入错误", "请选择有效分类", parent=dialog)
                return

            date_str = date_var.get().strip()
            try:
                parts = date_str.split("-")
                if len(parts) != 3:
                    raise ValueError
                date(int(parts[0]), int(parts[1]), int(parts[2]))
            except (ValueError, IndexError):
                messagebox.showerror("输入错误", "日期格式应为 YYYY-MM-DD", parent=dialog)
                return

            update_transaction(trans_id, amount, cat_map[cat_name], date_str, note_var.get())
            dialog.destroy()
            self.refresh()

        ttk.Button(dialog, text="✓ 保存", command=save).grid(
            row=4, column=0, columnspan=2, pady=20
        )
