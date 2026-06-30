"""统计标签页 — 月度饼图 + 年度趋势折线图"""

import tkinter as tk
from tkinter import ttk
from datetime import date

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

# —— 配置中文字体 ——
# 清除 matplotlib 字体缓存中的字体列表，强制重新扫描
fm._load_fontmanager(try_read_cache=False)
# 查找可用的中文字体
_cn_fonts = [f.name for f in fm.fontManager.ttflist if "YaHei" in f.name]
if _cn_fonts:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"] + plt.rcParams["font.sans-serif"]
else:
    # 备选：SimHei
    _cn_fonts = [f.name for f in fm.fontManager.ttflist if "SimHei" in f.name]
    if _cn_fonts:
        plt.rcParams["font.sans-serif"] = ["SimHei"] + plt.rcParams["font.sans-serif"]
plt.rcParams["axes.unicode_minus"] = False  # 防止负号显示异常

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from bookkeeper.db import get_monthly_summary, get_monthly_totals, get_year_monthly_totals


class ReportTab:
    def __init__(self, notebook):
        self.frame = ttk.Frame(notebook)
        today = date.today()
        self._year_var = tk.IntVar(value=today.year)
        self._month_var = tk.IntVar(value=today.month)

        self._build_ui()

    def _build_ui(self):
        # ── 控制栏 ──
        ctrl = ttk.Frame(self.frame)
        ctrl.pack(fill=tk.X, padx=20, pady=(15, 5))

        ttk.Label(ctrl, text="统计报表", font=("", 16, "bold")).pack(side=tk.LEFT)

        ttk.Label(ctrl, text="月份：").pack(side=tk.LEFT, padx=(30, 4))
        month_spin = ttk.Spinbox(
            ctrl, from_=1, to=12, textvariable=self._month_var, width=3
        )
        month_spin.pack(side=tk.LEFT)

        ttk.Label(ctrl, text="年份：").pack(side=tk.LEFT, padx=(10, 4))
        year_spin = ttk.Spinbox(
            ctrl, from_=2000, to=2100, textvariable=self._year_var, width=5
        )
        year_spin.pack(side=tk.LEFT)

        ttk.Button(ctrl, text="🔍 查询", command=self.refresh).pack(side=tk.LEFT, padx=10)

        # ── 月度汇总数字 ──
        self._summary_frame = ttk.Frame(self.frame)
        self._summary_frame.pack(fill=tk.X, padx=20, pady=5)

        self._lbl_income = ttk.Label(self._summary_frame, text="", font=("", 13, "bold"))
        self._lbl_income.pack(side=tk.LEFT, padx=(0, 25))
        self._lbl_expense = ttk.Label(self._summary_frame, text="", font=("", 13, "bold"))
        self._lbl_expense.pack(side=tk.LEFT, padx=(0, 25))
        self._lbl_balance = ttk.Label(self._summary_frame, text="", font=("", 13, "bold"))
        self._lbl_balance.pack(side=tk.LEFT)

        # ── 图表区域 ──
        self._fig = Figure(figsize=(9, 5.5), dpi=100)
        self._canvas = FigureCanvasTkAgg(self._fig, master=self.frame)
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

    def refresh(self):
        """刷新报表"""
        year = self._year_var.get()
        month = self._month_var.get()

        self._fig.clear()

        # ── 左图：当月分类饼图 ──
        ax_pie = self._fig.add_subplot(1, 2, 1)
        self._draw_pie(ax_pie, year, month)

        # ── 右图：年度趋势折线图 ──
        ax_line = self._fig.add_subplot(1, 2, 2)
        self._draw_trend(ax_line, year)

        self._fig.tight_layout(pad=3)
        self._canvas.draw()

        # ── 更新月度汇总 ──
        income, expense = get_monthly_totals(year, month)
        self._lbl_income.configure(text=f"📥 收入：¥{income:.2f}")
        self._lbl_expense.configure(text=f"📤 支出：¥{expense:.2f}")
        balance = income - expense
        color = "#27ae60" if balance >= 0 else "#e74c3c"
        self._lbl_balance.configure(text=f"💰 结余：¥{balance:.2f}", foreground=color)

    def _draw_pie(self, ax, year, month):
        """绘制当月分类饼图"""
        data = get_monthly_summary(year, month)

        # 分离收入/支出
        income_data = [(d["category_name"] or "未分类", d["total"]) for d in data if d["type"] == "income"]
        expense_data = [(d["category_name"] or "未分类", d["total"]) for d in data if d["type"] == "expense"]

        # 绘制支出饼图（内圈）+ 收入饼图（外圈）用两个子图
        # 这里简化：当月的收支占比（收入 vs 支出总额），以及支出分类明细

        total_income = sum(v for _, v in income_data)
        total_expense = sum(v for _, v in expense_data)

        if total_expense > 0:
            labels = [f"{name}\n¥{val:.0f}" for name, val in expense_data]
            sizes = [val for _, val in expense_data]
            wedges, texts, autotexts = ax.pie(
                sizes,
                labels=labels,
                autopct="%1.1f%%",
                startangle=90,
                pctdistance=0.75,
            )
            for t in autotexts:
                t.set_fontsize(7)
            for t in texts:
                t.set_fontsize(8)
            ax.set_title(f"{year}年{month}月 — 支出分布", fontsize=11, fontweight="bold")
        else:
            ax.text(0.5, 0.5, "暂无支出数据", ha="center", va="center", fontsize=12, color="gray")
            ax.set_title(f"{year}年{month}月 — 支出分布", fontsize=11, fontweight="bold")

    def _draw_trend(self, ax, year):
        """绘制年度收支趋势折线图"""
        data = get_year_monthly_totals(year)

        months = list(range(1, 13))
        income_vals = [0.0] * 12
        expense_vals = [0.0] * 12

        for d in data:
            m = d["month"]
            if 1 <= m <= 12:
                income_vals[m - 1] = d["income"]
                expense_vals[m - 1] = d["expense"]

        x = months
        ax.plot(x, income_vals, "o-", color="#27ae60", linewidth=2, markersize=5, label="收入")
        ax.plot(x, expense_vals, "s-", color="#e74c3c", linewidth=2, markersize=5, label="支出")

        # 填充区域
        ax.fill_between(x, income_vals, alpha=0.1, color="#27ae60")
        ax.fill_between(x, expense_vals, alpha=0.1, color="#e74c3c")

        ax.set_title(f"{year}年 收支趋势", fontsize=11, fontweight="bold")
        ax.set_xlabel("月份")
        ax.set_ylabel("金额 (¥)")
        ax.set_xticks(months)
        ax.set_xticklabels([f"{m}月" for m in months], fontsize=8)
        ax.legend(fontsize=9)
        ax.grid(True, linestyle="--", alpha=0.5)

        # 格式化 y 轴
        ax.yaxis.set_major_formatter(plt_format())

        # 确保 y 轴从 0 开始
        ax.set_ylim(bottom=0)


def plt_format():
    """返回一个简单的格式化函数"""
    from matplotlib.ticker import FuncFormatter
    return FuncFormatter(lambda x, _: f"¥{x:.0f}" if x < 10000 else f"¥{x/10000:.1f}万")
