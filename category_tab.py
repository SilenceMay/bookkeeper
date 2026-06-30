"""分类管理标签页 — 查看 / 添加 / 删除收支分类"""

import tkinter as tk
from tkinter import ttk, messagebox

from bookkeeper.db import get_categories, add_category, delete_category


class CategoryTab:
    def __init__(self, notebook):
        self.frame = ttk.Frame(notebook)
        self._build_ui()

    def _build_ui(self):
        # ── 顶部说明 ──
        header = ttk.Frame(self.frame)
        header.pack(fill=tk.X, padx=20, pady=(20, 5))
        ttk.Label(header, text="分类管理", font=("", 16, "bold")).pack(side=tk.LEFT)
        ttk.Label(header, text="灰色分类为系统预设，不可删除", foreground="gray").pack(
            side=tk.RIGHT
        )

        # ── 左右两栏 ──
        panes = ttk.PanedWindow(self.frame, orient=tk.HORIZONTAL)
        panes.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # 收入分类
        self._income_frame = ttk.LabelFrame(panes, text="📥 收入分类", padding=10)
        panes.add(self._income_frame, weight=1)

        self._income_list = tk.Listbox(
            self._income_frame, font=("", 12), activestyle="none"
        )
        self._income_list.pack(fill=tk.BOTH, expand=True)

        income_btn_frame = ttk.Frame(self._income_frame)
        income_btn_frame.pack(fill=tk.X, pady=(8, 0))

        self._income_entry = ttk.Entry(income_btn_frame, font=("", 12), width=12)
        self._income_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(
            income_btn_frame, text="＋ 添加", command=lambda: self._add("income")
        ).pack(side=tk.RIGHT)
        ttk.Button(
            income_btn_frame, text="🗑 删除", command=lambda: self._delete("income")
        ).pack(side=tk.RIGHT, padx=4)

        # 支出分类
        self._expense_frame = ttk.LabelFrame(panes, text="📤 支出分类", padding=10)
        panes.add(self._expense_frame, weight=1)

        self._expense_list = tk.Listbox(
            self._expense_frame, font=("", 12), activestyle="none"
        )
        self._expense_list.pack(fill=tk.BOTH, expand=True)

        expense_btn_frame = ttk.Frame(self._expense_frame)
        expense_btn_frame.pack(fill=tk.X, pady=(8, 0))

        self._expense_entry = ttk.Entry(expense_btn_frame, font=("", 12), width=12)
        self._expense_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ttk.Button(
            expense_btn_frame, text="＋ 添加", command=lambda: self._add("expense")
        ).pack(side=tk.RIGHT)
        ttk.Button(
            expense_btn_frame, text="🗑 删除", command=lambda: self._delete("expense")
        ).pack(side=tk.RIGHT, padx=4)

    def refresh(self):
        """刷新分类列表"""
        self._income_list.delete(0, tk.END)
        self._expense_list.delete(0, tk.END)

        self._income_cats = get_categories("income")
        self._expense_cats = get_categories("expense")

        for c in self._income_cats:
            label = c["name"] if c["is_default"] else f"{c['name']} ✎"
            self._income_list.insert(tk.END, label)
            if c["is_default"]:
                self._income_list.itemconfig(tk.END, foreground="gray")

        for c in self._expense_cats:
            label = c["name"] if c["is_default"] else f"{c['name']} ✎"
            self._expense_list.insert(tk.END, label)
            if c["is_default"]:
                self._expense_list.itemconfig(tk.END, foreground="gray")

    def _add(self, cat_type):
        """添加分类"""
        entry = self._income_entry if cat_type == "income" else self._expense_entry
        name = entry.get().strip()
        if not name:
            messagebox.showerror("输入错误", "请输入分类名称")
            return
        add_category(name, cat_type)
        entry.delete(0, tk.END)
        self.refresh()

    def _delete(self, cat_type):
        """删除选中的分类"""
        listbox = self._income_list if cat_type == "income" else self._expense_list
        cats = self._income_cats if cat_type == "income" else self._expense_cats

        selection = listbox.curselection()
        if not selection:
            messagebox.showerror("操作错误", "请先选择一个分类")
            return

        idx = selection[0]
        cat = cats[idx]
        if cat["is_default"]:
            messagebox.showerror("操作错误", "系统预设分类不可删除")
            return

        ok = delete_category(cat["id"])
        if ok:
            self.refresh()
        else:
            messagebox.showerror("操作错误", "删除失败，该分类可能已被使用")
