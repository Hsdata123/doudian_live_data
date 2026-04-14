# -*- coding: utf-8 -*-
"""
抖音直播数据解析入库脚本

使用方法:
    python import_data.py

功能:
    1. 解析 proxy/captured_data 目录下的抓取数据
    2. 初始化数据库表结构
    3. 将解析后的数据存入数据库
"""

import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from parser import LiveDataParser
from database import DatabaseManager


def main():
    print("=" * 50)
    print("抖音直播数据解析入库")
    print("=" * 50)

    # 步骤1: 解析数据
    print("\n[1/3] 正在解析数据...")
    parser = LiveDataParser()
    parsed_data = parser.parse_all()

    # 统计各类型数据数量
    for data_type, records in parsed_data.items():
        print(f"  - {data_type}: {len(records)} 条")

    # 步骤2: 初始化数据库表
    print("\n[2/3] 正在初始化数据库表...")
    db = DatabaseManager()
    db.init_tables()
    print("  数据库表初始化完成")

    # 步骤3: 保存数据
    print("\n[3/3] 正在保存数据到数据库...")
    result = db.save_all_data(parsed_data)

    print("\n保存结果:")
    for table, count in result.items():
        print(f"  - {table}: {count} 条")

    db.close()
    print("\n数据库连接已关闭")

    print("\n" + "=" * 50)
    print("数据解析入库完成!")
    print("=" * 50)


if __name__ == "__main__":
    main()
