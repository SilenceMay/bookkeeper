"""程序入口"""

import sys
import os

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bookkeeper.db import init_db
from bookkeeper.app import BookkeeperApp


def main():
    init_db()
    app = BookkeeperApp()
    app.run()


if __name__ == "__main__":
    main()
