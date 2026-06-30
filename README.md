# Bookkeeper

个人记账应用，基于 Python + tkinter + SQLite 构建。

## 功能

| 模块 | 说明 |
|------|------|
| ✏ **记账** | 快速记录收入 / 支出，选择分类和日期 |
| 📋 **明细** | 查看、筛选、编辑、删除所有交易记录 |
| 📊 **统计** | 月度收支汇总图表 |
| 💰 **预算** | 设置月度预算，超支预警 |
| 🏷 **分类** | 自定义收入 / 支出分类 |

## 运行

```bash
# 安装依赖
pip install matplotlib

# 启动
cd bookkeeper
python main.py
```

## 技术栈

- **语言**：Python 3
- **UI**：tkinter（ttk.Notebook + Treeview）
- **数据库**：SQLite
- **图表**：matplotlib

## 项目结构

```
bookkeeper/
├── main.py           # 入口
├── app.py            # 主窗口 + 标签页容器
├── db.py             # 数据库初始化、建表、CRUD
├── record_tab.py     # 记账标签页
├── transaction_tab.py# 交易明细标签页
├── report_tab.py     # 统计报表标签页
├── budget_tab.py     # 预算管理标签页
├── category_tab.py   # 分类管理标签页
└── requirements.txt
```
