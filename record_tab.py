"""记账标签页 — 快速添加收入/支出记录"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from bookkeeper.db import get_categories, add_transaction, get_transactions


class RecordTab:
    def __init__(self, notebook):
        self.frame = ttk.Frame(notebook)
        self._trans_type = tk.StringVar(value="expense")
        self._amount_var = tk.StringVar()
        self._category_var = tk.StringVar()
        self._date_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self._note_var = tk.StringVar()

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # ── 顶部：类型切换 ──
        top = ttk.Frame(self.frame)
        top.pack(fill=tk.X, padx=20, pady=(20, 10))

        ttk.Label(top, text="记录一笔", font=("", 16, "bold")).pack(side=tk.LEFT)

        type_frame = ttk.Frame(top)
        type_frame.pack(side=tk.RIGHT)

        self._expense_btn = ttk.Button(
            type_frame, text="📤 支出", command=lambda: self._switch_type("expense")
        )
        self._expense_btn.pack(side=tk.LEFT, padx=2)

        self._income_btn = ttk.Button(
            type_frame, text="📥 收入", command=lambda: self._switch_type("income")
        )
        self._income_btn.pack(side=tk.LEFT, padx=2)

        # ── 表单区域 ──
        form = ttk.LabelFrame(self.frame, text="交易信息", padding=15)
        form.pack(fill=tk.X, padx=20, pady=5)

        # 金额
        ttk.Label(form, text="金额 (¥)：").grid(row=0, column=0, sticky=tk.W, pady=6)
        self._amount_entry = ttk.Entry(form, textvariable=self._amount_var, width=30, font=("", 13))
        self._amount_entry.grid(row=0, column=1, sticky=tk.W, pady=6, padx=(10, 30))
        self._amount_entry.focus_set()

        # 分类
        ttk.Label(form, text="分类：").grid(row=0, column=2, sticky=tk.W, pady=6)
        self._category_combo = ttk.Combobox(
            form, textvariable=self._category_var, state="readonly", width=18, font=("", 12)
        )
        self._category_combo.grid(row=0, column=3, sticky=tk.W, pady=6, padx=(10, 0))

        # 日期
        ttk.Label(form, text="日期：").grid(row=1, column=0, sticky=tk.W, pady=6)
        self._date_entry = ttk.Entry(form, textvariable=self._date_var, width=18, font=("", 12))
        self._date_entry.grid(row=1, column=1, sticky=tk.W, pady=6, padx=(10, 30))

        # 备注
        ttk.Label(form, text="备注：").grid(row=1, column=2, sticky=tk.W, pady=6)
        self._note_entry = ttk.Entry(form, textvariable=self._note_var, width=22, font=("", 12))
        self._note_entry.grid(row=1, column=3, sticky=tk.W, pady=6, padx=(10, 0))

        # 添加按钮
        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=(15, 5))
        self._add_btn = ttk.Button(btn_frame, text="✓ 添加记录", command=self._add_record)
        self._add_btn.pack(ipadx=20)

        # ── 最近记录预览 ──
        preview_frame = ttk.LabelFrame(self.frame, text="最近记录", padding=10)
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        columns = ("date", "type", "category", "amount", "note")
        self._tree = ttk.Treeview(preview_frame, columns=columns, show="headings", height=8)
        self._tree.heading("date", text="日期")
        self._tree.heading("type", text="类型")
        self._tree.heading("category", text="分类")
        self._tree.heading("amount", text="金额")
        self._tree.heading("note", text="备注")

        self._tree.column("date", width=100, anchor=tk.CENTER)
        self._tree.column("type", width=60, anchor=tk.CENTER)
        self._tree.column("category", width=100, anchor=tk.CENTER)
        self._tree.column("amount", width=100, anchor=tk.E)
        self._tree.column("note", width=200, anchor=tk.W)

        scrollbar = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 初始状态
        self._switch_type("expense")

    def _switch_type(self, trans_type):
        """切换收入/支出模式"""
        self._trans_type.set(trans_type)
        if trans_type == "expense":
            self._expense_btn.configure(style="Accent.TButton")
            self._income_btn.configure(style="TButton")
        else:
            self._income_btn.configure(style="Accent.TButton")
            self._expense_btn.configure(style="TButton")

        # 更新分类下拉
        categories = get_categories(trans_type)
        self._cat_map = {c["name"]: c["id"] for c in categories}
        self._category_combo["values"] = list(self._cat_map.keys())
        if self._cat_map:
            self._category_combo.current(0)

        # 更新按钮颜色（通过文字提示）
        color = "#e74c3c" if trans_type == "expense" else "#27ae60"
        self._add_btn.configure(text=f"✓ 添加{'支出' if trans_type == 'expense' else '收入'}")

    def _add_record(self):
        """添加交易记录"""
        # 校验金额
        try:
            amount = float(self._amount_var.get().strip())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的正数金额")
            return

        # 校验分类
        cat_name = self._category_var.get()
        if not cat_name:
            messagebox.showerror("输入错误", "请选择一个分类")
            return
        category_id = self._cat_map.get(cat_name)

        # 校验日期
        date_str = self._date_var.get().strip()
        try:
            # 简单校验 YYYY-MM-DD
            parts = date_str.split("-")
            if len(parts) != 3:
                raise ValueError
            date(int(parts[0]), int(parts[1]), int(parts[2]))
        except (ValueError, IndexError):
            messagebox.showerror("输入错误", "日期格式不正确，请使用 YYYY-MM-DD")
            return

        note = self._note_var.get().strip()

        add_transaction(amount, self._trans_type.get(), category_id, date_str, note)

        # 清空表单
        self._amount_var.set("")
        self._note_var.set("")
        self._amount_entry.focus_set()

        # 刷新预览
        self.refresh()

    def refresh(self):
        """刷新最近记录预览"""
        # 清空
        for item in self._tree.get_children():
            self._tree.delete(item)

        # 加载最近 10 条
        rows = get_transactions(limit=10)
        for r in rows:
            type_label = "📥收入" if r["type"] == "income" else "📤支出"
            self._tree.insert(
                "",
                tk.END,
                values=(
                    r["date"],
                    type_label,
                    r["category_name"] or "-",
                    f"¥{r['amount']:.2f}",
                    r["note"] or "",
                ),
            )
