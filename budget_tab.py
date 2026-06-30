"""预算管理标签页 — 设置月度预算 + 查看各类别支出进度"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from bookkeeper.db import get_budget, set_budget, get_budget_progress


class BudgetTab:
    def __init__(self, notebook):
        self.frame = ttk.Frame(notebook)
        today = date.today()
        self._year_var = tk.IntVar(value=today.year)
        self._month_var = tk.IntVar(value=today.month)
        self._budget_var = tk.StringVar()

        self._build_ui()

    def _build_ui(self):
        # ── 控制栏 ──
        ctrl = ttk.Frame(self.frame)
        ctrl.pack(fill=tk.X, padx=20, pady=(15, 5))

        ttk.Label(ctrl, text="预算管理", font=("", 16, "bold")).pack(side=tk.LEFT)

        ttk.Label(ctrl, text="月份：").pack(side=tk.LEFT, padx=(30, 4))
        ttk.Spinbox(ctrl, from_=1, to=12, textvariable=self._month_var, width=3).pack(side=tk.LEFT)
        ttk.Label(ctrl, text="年份：").pack(side=tk.LEFT, padx=(10, 4))
        ttk.Spinbox(ctrl, from_=2000, to=2100, textvariable=self._year_var, width=5).pack(side=tk.LEFT)

        # ── 预算设置区 ──
        set_frame = ttk.LabelFrame(self.frame, text="设置预算", padding=12)
        set_frame.pack(fill=tk.X, padx=20, pady=10)

        ttk.Label(set_frame, text="月度预算 (¥)：", font=("", 12)).pack(side=tk.LEFT)
        ttk.Entry(set_frame, textvariable=self._budget_var, font=("", 13), width=15).pack(
            side=tk.LEFT, padx=10
        )
        ttk.Button(set_frame, text="✓ 保存预算", command=self._save_budget).pack(side=tk.LEFT, padx=5)
        ttk.Button(set_frame, text="🔍 查询", command=self.refresh).pack(side=tk.LEFT, padx=5)

        # ── 预算概览 ──
        self._overview_frame = ttk.Frame(self.frame)
        self._overview_frame.pack(fill=tk.X, padx=20, pady=5)

        self._lbl_budget = ttk.Label(self._overview_frame, text="", font=("", 13, "bold"))
        self._lbl_budget.pack(side=tk.LEFT, padx=(0, 20))
        self._lbl_spent = ttk.Label(self._overview_frame, text="", font=("", 13, "bold"))
        self._lbl_spent.pack(side=tk.LEFT, padx=(0, 20))
        self._lbl_percent = ttk.Label(self._overview_frame, text="", font=("", 13, "bold"))
        self._lbl_percent.pack(side=tk.LEFT)

        # 总进度条
        self._progress = ttk.Progressbar(
            self.frame, orient=tk.HORIZONTAL, mode="determinate", length=500
        )
        self._progress.pack(fill=tk.X, padx=20, pady=5)

        # ── 分类明细 ──
        detail_frame = ttk.LabelFrame(self.frame, text="分类支出明细", padding=10)
        detail_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 使用 Canvas + 内嵌 Frame 实现可滚动
        canvas = tk.Canvas(detail_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=canvas.yview)
        self._detail_inner = ttk.Frame(canvas)

        self._detail_inner.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self._detail_inner, anchor=tk.NW)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 存储 canvas 引用以便后续使用
        self._detail_canvas = canvas

    def refresh(self):
        """刷新预算数据"""
        year = self._year_var.get()
        month = self._month_var.get()
        month_str = f"{year}-{month:02d}"

        # 加载已设置的预算
        budget = get_budget(month_str)
        if budget:
            self._budget_var.set(str(budget["amount"]))
        else:
            self._budget_var.set("")

        # 加载执行情况
        progress = get_budget_progress(month_str)

        budget_amount = progress["budget_amount"]
        spent = progress["spent"]
        percent = progress["percent"]

        self._lbl_budget.configure(text=f"📌 预算：¥{budget_amount:.2f}")
        self._lbl_spent.configure(text=f"📤 已支出：¥{spent:.2f}")

        if budget_amount > 0:
            if percent >= 100:
                self._lbl_percent.configure(text=f"⚠ 已超支！({percent:.1f}%)", foreground="#e74c3c")
            elif percent >= 80:
                self._lbl_percent.configure(text=f"⚡ 即将超支 ({percent:.1f}%)", foreground="#e67e22")
            else:
                self._lbl_percent.configure(text=f"✅ 预算使用 {percent:.1f}%", foreground="#27ae60")

            self._progress["value"] = min(percent, 100)
            # 超支时变红
            style = ttk.Style()
            if percent >= 100:
                style.configure("red.Horizontal.TProgressbar", troughcolor="#f5f5f5", background="#e74c3c")
                self._progress.configure(style="red.Horizontal.TProgressbar")
            else:
                self._progress.configure(style="TProgressbar")
        else:
            self._lbl_percent.configure(text="📝 尚未设置预算", foreground="gray")
            self._progress["value"] = 0

        # ── 分类明细进度条 ──
        for w in self._detail_inner.winfo_children():
            w.destroy()

        by_cat = progress["by_category"]
        if not by_cat:
            ttk.Label(self._detail_inner, text="暂无支出数据", foreground="gray").pack(pady=10)
            return

        for i, cat in enumerate(by_cat):
            row = ttk.Frame(self._detail_inner)
            row.pack(fill=tk.X, pady=3)

            # 分类名 + 金额
            ttk.Label(row, text=f"{cat['name']}", width=10, font=("", 10)).pack(side=tk.LEFT)
            ttk.Label(row, text=f"¥{cat['total']:.2f}", width=12, font=("", 10)).pack(side=tk.LEFT)

            # 进度条
            if budget_amount > 0:
                cat_pct = min(cat["total"] / budget_amount, 1.0) if budget_amount > 0 else 0
            else:
                cat_pct = 0
            bar = ttk.Progressbar(row, orient=tk.HORIZONTAL, length=300, value=cat_pct * 100)
            bar.pack(side=tk.LEFT, padx=5)

            # 百分比
            pct_color = "gray"
            if budget_amount > 0:
                pct_color = "#27ae60"
                if cat["total"] / budget_amount > 0.8:
                    pct_color = "#e74c3c"
                elif cat["total"] / budget_amount > 0.5:
                    pct_color = "#e67e22"
            ttk.Label(row, text=f"{cat['total']/budget_amount*100:.1f}%" if budget_amount > 0 else "-",
                      foreground=pct_color, font=("", 10, "bold")).pack(side=tk.LEFT)

    def _save_budget(self):
        """保存预算"""
        year = self._year_var.get()
        month = self._month_var.get()
        month_str = f"{year}-{month:02d}"

        try:
            amount = float(self._budget_var.get().strip())
            if amount < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的非负金额")
            return

        set_budget(month_str, amount)
        messagebox.showinfo("成功", f"已设置 {month_str} 的预算为 ¥{amount:.2f}")
        self.refresh()
