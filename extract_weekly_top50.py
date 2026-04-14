# -*- coding: utf-8 -*-
"""
从数据库提取每周TOP50数据并生成Excel
数据来源: qianchuan_sucai.t_material_data
视频链接: qianchuan_sucai.qianchuan_video_info
"""

import pymysql
import pandas as pd
import os
from datetime import datetime


def get_db_connection():
    """获取数据库连接"""
    return pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',
        database='qianchuan_sucai',
        charset='utf8mb4'
    )


def get_all_weeks(conn):
    """获取所有有数据的周"""
    query = """
    SELECT YEARWEEK(日期, 1) as year_week, MIN(日期) as week_start, MAX(日期) as week_end
    FROM t_material_data
    WHERE 素材ID != '-'
    GROUP BY YEARWEEK(日期, 1)
    ORDER BY year_week
    """
    cursor = conn.cursor()
    cursor.execute(query)
    weeks = cursor.fetchall()
    cursor.close()
    return weeks


def get_video_info(conn):
    """获取所有视频信息"""
    query = "SELECT material_id, video_url FROM qianchuan_video_info"
    cursor = conn.cursor()
    cursor.execute(query)
    video_info = {str(row[0]): row[1] for row in cursor.fetchall()}
    cursor.close()
    return video_info


def get_material_names(conn):
    """获取素材名称"""
    query = 'SELECT DISTINCT 素材ID, 全域素材视频名称 FROM t_material_data WHERE 素材ID != "-"'
    cursor = conn.cursor()
    cursor.execute(query)
    material_names = {row[0]: row[1] for row in cursor.fetchall()}
    cursor.close()
    return material_names


def get_weekly_top50(conn, week_start, week_end, video_info, material_names):
    """获取指定周的TOP50数据"""
    query = f"""
    SELECT 素材ID,
           SUM(整体消耗) as 整体消耗,
           SUM(整体成交金额)/SUM(整体消耗) as 整体支付ROI,
           SUM(整体成交金额) as 整体成交金额,
           SUM(整体成交订单数) as 整体成交订单数,
           SUM(整体消耗)/SUM(整体成交订单数) as 整体成交订单成本,
           SUM(整体点击次数)/SUM(整体展现次数) as 整体点击率,
           SUM(整体成交订单数)/SUM(整体点击次数) as 整体转化率,
           SUM(整体消耗)/SUM(整体消耗/(整体消耗占比/100)) as 整体消耗占比,
           SUM(整体成交金额)/SUM(整体成交金额/(整体成交金额占比/100)) as 整体成交金额占比,
           SUM(整体消耗)/SUM(整体展现次数)*1000 as 整体千次展现费用,
           SUM(整体展现次数) as 整体展现次数,
           SUM(视频播放数) as 视频播放数,
           SUM(10秒播放率/100*视频播放数)/SUM(视频播放数) as 10秒播放率,
           SUM(3秒播放率/100*视频播放数)/SUM(视频播放数) as 3秒播放率,
           SUM(视频完播数) as 视频完播数,
           SUM(视频完播数)/SUM(视频播放数) as 视频完播率
    FROM t_material_data
    WHERE 日期 BETWEEN '{week_start}' AND '{week_end}' AND 素材ID != '-'
    GROUP BY 素材ID
    ORDER BY 整体消耗 DESC
    LIMIT 50
    """
    cursor = conn.cursor()
    cursor.execute(query)
    rows = cursor.fetchall()
    cursor.close()

    # 计算周数
    month = week_start.month
    week_num = f'{month}周'

    all_data = []
    for rank, row in enumerate(rows, 1):
        material_id = str(row[0])
        video_url = video_info.get(material_id, '')
        material_name = material_names.get(material_id, '')

        # 格式化日期段
        date_range = f'{month}月{week_start.day}日-{month}月{week_end.day}日'

        all_data.append({
            '月': month,
            '日期段': date_range,
            '周': week_num,
            '序号': rank,
            '视频链接': video_url if video_url else '',
            '素材ID': material_id,
            '素材名称': material_name,
            '消耗': row[1],
            '整体支付ROI': row[2],
            '成交金额': row[3],
            '整体成交订单数': row[4],
            '整体成交订单成本': row[5],
            '整体点击率': row[6],
            '整体转化率': row[7],
            '整体消耗占比': row[8],
            '整体成交金额占比': row[9],
            '整体千次展示费用': row[10],
            '整体展示次数': row[11],
            '视频播放数': row[12],
            '10秒播放率': row[13],
            '3秒播放率': row[14],
            '视频完播数': row[15],
            '视频完播率': row[16]
        })

    return all_data


def main():
    """主函数"""
    # 配置输出目录
    output_dir = r'D:\python project\doudian_live_data\output'
    os.makedirs(output_dir, exist_ok=True)

    # 连接数据库
    print('正在连接数据库...')
    conn = get_db_connection()
    print('数据库连接成功')

    # 获取数据
    print('正在获取周数据...')
    weeks = get_all_weeks(conn)
    print(f'发现 {len(weeks)} 周数据')

    print('正在获取视频信息...')
    video_info = get_video_info(conn)
    print(f'获取到 {len(video_info)} 条视频信息')

    print('正在获取素材名称...')
    material_names = get_material_names(conn)
    print(f'获取到 {len(material_names)} 个素材名称')

    # 提取所有周的数据
    all_data = []
    for i, week in enumerate(weeks, 1):
        year_week = week[0]
        week_start = week[1]
        week_end = week[2]
        print(f'正在处理第 {i}/{len(weeks)} 周: {week_start} - {week_end}')

        week_data = get_weekly_top50(conn, week_start, week_end, video_info, material_names)
        all_data.extend(week_data)
        print(f'  获取到 {len(week_data)} 条记录')

    conn.close()
    print('数据库连接已关闭')

    # 创建DataFrame
    df = pd.DataFrame(all_data)

    # 排列列顺序
    columns = [
            '月',
            '日期段',
            '周',
            '序号',
            '视频链接',
            '素材ID',
            '素材名称',
            '消耗',
            '整体支付ROI',
            '成交金额',
            '整体成交订单数',
            '整体成交订单成本',
            '整体点击率',
            '整体转化率',
            '整体消耗占比',
            '整体成交金额占比',
            '整体千次展示费用',
            '整体展示次数',
            '视频播放数',
            '10秒播放率',
            '3秒播放率',
            '视频完播数',
            '视频完播率'
    ]
    df = df[columns]

    # 保存到Excel
    output_file = os.path.join(output_dir, '每周TOP50_数据库提取.xlsx')
    df.to_excel(output_file, index=False, sheet_name='每周TOP50')

    print(f'\n数据已保存到: {output_file}')
    print(f'共 {len(df)} 条记录')
    print(f'涵盖 {len(weeks)} 周数据')

    return output_file


if __name__ == '__main__':
    main()
