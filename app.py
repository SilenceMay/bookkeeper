"""主窗口 — ttk.Notebook 框架，容纳 5 个标签页"""

import tkinter as tk
from tkinter import ttk

from bookkeeper.record_tab import RecordTab
from bookkeeper.transaction_tab import TransactionTab
from bookkeeper.report_tab import ReportTab
from bookkeeper.budget_tab import BudgetTab
from bookkeeper.category_tab import CategoryTab


class BookkeeperApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("个人记账本")
        self.root.geometry("960x700")
        self.root.minsize(800, 600)

        # 全局样式
        style = ttk.Style()
        style.theme_use("clam")

        # Notebook（标签页容器）
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # 创建各标签页
        self.record_tab = RecordTab(self.notebook)
        self.transaction_tab = TransactionTab(self.notebook)
        self.report_tab = ReportTab(self.notebook)
        self.budget_tab = BudgetTab(self.notebook)
        self.category_tab = CategoryTab(self.notebook)

        # 添加标签页
        self.notebook.add(self.record_tab.frame, text="  ✏ 记账  ")
        self.notebook.add(self.transaction_tab.frame, text="  📋 明细  ")
        self.notebook.add(self.report_tab.frame, text="  📊 统计  ")
        self.notebook.add(self.budget_tab.frame, text="  💰 预算  ")
        self.notebook.add(self.category_tab.frame, text="  🏷 分类  ")

        # 切换标签页时的刷新逻辑
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        # 窗口关闭确认
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_tab_changed(self, event):
        """标签页切换时刷新对应页面数据"""
        selected = self.notebook.select()
        tab_id = self.notebook.index(selected)
        tabs = [
            self.record_tab,
            self.transaction_tab,
            self.report_tab,
            self.budget_tab,
            self.category_tab,
        ]
        if tab_id < len(tabs):
            tabs[tab_id].refresh()

    def _on_close(self):
        self.root.destroy()

    def run(self):
        """启动主循环"""
        self.root.mainloop()
