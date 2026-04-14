# -*- coding: utf-8 -*-
"""
根据导出sql.txt中的SQL查询数据并导出到Excel（多个sheet）
"""

import pymysql
from pymysql import cursors
import pandas as pd
import sys
import os
from datetime import datetime

# 设置UTF-8输出
sys.stdout.reconfigure(encoding='utf-8')


def get_db_connection():
    """获取数据库连接"""
    return pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',
        database='doudian_live',
        charset='utf8mb4',
        cursorclass=cursors.DictCursor
    )


def get_flow_data():
    """获取直播流量数据"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
        select DATE_FORMAT(live_start_time,"%y-%m-%d") live_start_day,a.room_id,
          sum(case when channel_name = '短视频引流' then watch_ratio else 0 end) channel_watch_ratio1,
          sum(case when channel_name = '短视频引流' then pay_ratio else 0 end) channel_pay_ratio1,
          sum(case when channel_name = '短视频引流' then gpm else 0 end)/100 channel_gpm1,

          sum(case when channel_name = '其他' then watch_ratio else 0 end) channel_watch_ratio2,
          sum(case when channel_name = '其他' then pay_ratio else 0 end) channel_pay_ratio2,
          sum(case when channel_name = '其他' then gpm else 0 end)/100 channel_gpm2,

          sum(case when channel_name = '直播推荐' then watch_ratio else 0 end) channel_watch_ratio3,
          sum(case when channel_name = '直播推荐' then pay_ratio else 0 end) channel_pay_ratio3,
          sum(case when channel_name = '直播推荐' then gpm else 0 end)/100 channel_gpm3,

          sum(case when channel_name = '搜索' then watch_ratio else 0 end) channel_watch_ratio4,
          sum(case when channel_name = '搜索' then pay_ratio else 0 end) channel_pay_ratio4,
          sum(case when channel_name = '搜索' then gpm else 0 end)/100 channel_gpm4,

          sum(case when channel_name = '关注' then watch_ratio else 0 end) channel_watch_ratio5,
          sum(case when channel_name = '关注' then pay_ratio else 0 end) channel_pay_ratio5,
          sum(case when channel_name = '关注' then gpm else 0 end)/100 channel_gpm5,

          sum(case when channel_name = '抖音商城推荐' then watch_ratio else 0 end) channel_watch_ratio6,
          sum(case when channel_name = '抖音商城推荐' then pay_ratio else 0 end) channel_pay_ratio6,
          sum(case when channel_name = '抖音商城推荐' then gpm else 0 end)/100 channel_gpm6,

          sum(case when channel_name = '个人主页&店铺&橱窗' then watch_ratio else 0 end) channel_watch_ratio7,
          sum(case when channel_name = '个人主页&店铺&橱窗' then pay_ratio else 0 end) channel_pay_ratio7,
          sum(case when channel_name = '个人主页&店铺&橱窗' then gpm else 0 end)/100 channel_gpm7,

          sum(case when channel_name = '头条西瓜' then watch_ratio else 0 end) channel_watch_ratio8,
          sum(case when channel_name = '头条西瓜' then pay_ratio else 0 end) channel_pay_ratio9,
          sum(case when channel_name = '头条西瓜' then gpm else 0 end)/100 channel_gpm8,

          sum(case when channel_name = '活动页' then watch_ratio else 0 end) channel_watch_ratio8,
          sum(case when channel_name = '活动页' then pay_ratio else 0 end) channel_pay_ratio9,
          sum(case when channel_name = '活动页' then gpm else 0 end)/100 channel_gpm9
        from live_base_info a join flow_distribution b on a.room_id=b.room_id
        group by live_start_time,a.room_id
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()


def get_product_data():
    """获取直播商品数据"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
        select DATE_FORMAT(live_start_time,'%Y-%m-%d') live_date,b.room_id,
          max(case when d.product_index='1' then d.product_id else 0 end) product_id1,
          sum(case when d.product_index='1' then pay_amt/100 else 0 end) link_pay_1,
          sum(case when d.product_index='1' then pay_amt/link_pay_amt else 0 end) link_pay_ratio_1,
          sum(case when d.product_index ='1' then pay_combo_cnt else 0 end)/sum(case when d.product_index ='1' then product_click_ucnt else 0 end) link_pay_ucnt_ratio_1,

          max(case when d.product_index='2' then d.product_id else 0 end) product_id2,
          sum(case when d.product_index='2' then pay_amt/100 else 0 end) link_pay_2,
          sum(case when d.product_index='2' then pay_amt/link_pay_amt else 0 end) link_pay_ratio_2,
          sum(case when d.product_index ='2' then pay_combo_cnt else 0 end)/sum(case when d.product_index ='2' then product_click_ucnt else 0 end) link_pay_ucnt_ratio_2,

          max(case when d.product_index='3' then d.product_id else 0 end) product_id3,
          sum(case when d.product_index='3' then pay_amt/100 else 0 end) link_pay_3,
          sum(case when d.product_index='3' then pay_amt/link_pay_amt else 0 end) link_pay_ratio_3,
          sum(case when d.product_index='3' then pay_combo_cnt else 0 end)/sum(case when d.product_index='3' then product_click_ucnt else 0 end) link_pay_ucnt_ratio_3,


          max(case when d.product_index='4' then d.product_id else 0 end) product_id4,
          sum(case when d.product_index='4' then pay_amt/100 else 0 end) link_pay_4,
          sum(case when d.product_index='4' then pay_amt/link_pay_amt else 0 end) link_pay_ratio_4,
          sum(case when d.product_index ='4' then pay_combo_cnt else 0 end)/sum(case when d.product_index ='4' then product_click_ucnt else 0 end) link_pay_ucnt_ratio_4,


          max(case when d.product_index='5' then d.product_id else 0 end) product_id5,
          sum(case when d.product_index='5' then pay_amt/100 else 0 end) link_pay_5,
          sum(case when d.product_index='5' then pay_amt/link_pay_amt else 0 end) link_pay_ratio_5,
          sum(case when d.product_index='5' then pay_combo_cnt else 0 end)/sum(case when d.product_index ='5' then product_click_ucnt else 0 end) link_pay_ucnt_ratio_5,

          sum(case when d.product_index >5 then pay_amt/100 else 0 end) link_pay_else,
          sum(case when d.product_index >5 then pay_amt/link_pay_amt else 0 end) link_pay_ratio_else,
          sum(case when d.product_index >5 then pay_combo_cnt else 0 end)/sum(case when d.product_index >5 then product_click_ucnt else 0 end) link_pay_ucnt_ratio_else

        from live_base_info a join products b on a.room_id=b.room_id
        left join (
          select room_id,sum(pay_amt) link_pay_amt
          from products
          group by room_id
        ) c on b.room_id=c.room_id
        join product_dim d on b.product_id=d.product_id
        where d.create_time = "2026-04-14 11:27:50"
        group by DATE_FORMAT(live_start_time,'%Y-%m-%d'),b.room_id
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()


def get_portrait_overview_data():
    """获取直播首复购分析数据"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
        select begin_date,
          sum(case when user_type = 'first_purchase' then pay_amt/100 else 0 end) first_purchase_pay_amt,
          sum(case when user_type = 'first_purchase' then pay_amt_ratio else 0 end) first_purchase_pay_ratio,
          sum(case when user_type = 'repeat_purchase' then pay_amt/100 else 0 end) repeat_purchase_pay_amt,
          sum(case when user_type = 'repeat_purchase' then pay_amt_ratio else 0 end) repeat_purchase_pay_ratio
        from portrait_overview
        where content_type=1
        group by begin_date
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()


def get_portrait_info_data():
    """获取人群画像数据"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        sql = """
        SELECT DATE_FORMAT(a.live_start_time,'%Y-%m-%d') live_day, b.*,
          SUM(CASE WHEN b.user_type = 'watch' THEN b.count ELSE 0 END) OVER (PARTITION BY b.room_id) as watch_total,
          SUM(CASE WHEN b.user_type = 'pay' THEN b.count ELSE 0 END) OVER (PARTITION BY b.room_id) as pay_total
        FROM live_base_info a JOIN portrait_info b ON a.room_id = b.room_id
        ORDER BY a.room_id, b.distribution_type, b.user_type, b.dimension_name
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()


def format_portrait_data(data):
    """格式化人群画像数据，按直播间聚合，输出人群画像.xlsx格式"""
    if not data:
        return []

    # 按直播间分组
    room_data = {}
    for row in data:
        room_id = row['room_id']
        if room_id not in room_data:
            room_data[room_id] = {
                'room_id': room_id,
                'live_day': row['live_day'],
                'watch_total': row.get('watch_total', 0),
                'pay_total': row.get('pay_total', 0),
                'watch': {},
                'pay': {}
            }

        dist_type = row['distribution_type']
        dim_name = row['dimension_name']
        user_type = row['user_type']
        value = float(row['value']) if row['value'] else 0

        if user_type == 'watch':
            room_data[room_id]['watch'][dim_name] = value
        elif user_type == 'pay':
            room_data[room_id]['pay'][dim_name] = value

    # 定义维度顺序（与人群画像.xlsx一致）
    dimension_order = {
        '性别分布': ['男', '女'],
        '年龄分布': ['18-24', '25-30', '31-35', '36-40', '41-45', '46-50', '50+'],
        '地域分布': ['河南', '河北', '广东', '山东', '江苏'],
        '手机价格分布': ['0-1999', '2000-3999', '4000-6999', '7000-8999', '9000以上'],
        '活跃人群分布': ['小镇青年', '小镇中老年', 'Z世代', '精致妈妈', '新锐白领', '资深中产', '都市蓝领', '都市银发']
    }

    # 转换为列表格式
    results = []
    for room_id, info in room_data.items():
        result = {
            '日期': info['live_day'],
            'room_id': room_id
        }

        watch_data = info['watch']
        pay_data = info['pay']

        # 看播用户总数
        watch_total = info.get('watch_total', 0)
        pay_total = info.get('pay_total', 0)

        # 观众总数（看播用户数）
        result['观众总数'] = watch_total

        # 看播-性别：找到占比最大的
        gender_data = {k: v for k, v in watch_data.items() if k in ['男', '女']}
        if gender_data:
            max_gender = max(gender_data.items(), key=lambda x: x[1])
            result['性别(看播)'] = f"{max_gender[0]}-{round(max_gender[1] * 100, 1)}%"

        # 看播-年龄：找到占比最大的
        age_data = {k: v for k, v in watch_data.items() if k in ['18-24', '25-30', '31-35', '36-40', '41-45', '46-50', '50+']}
        if age_data:
            max_age = max(age_data.items(), key=lambda x: x[1])
            result['年龄(看播)'] = f"{max_age[0]}岁-{round(max_age[1] * 100, 1)}%"

        # 看播-地域：找到占比最大的
        region_data = {k: v for k, v in watch_data.items() if k in ['河南', '河北', '广东', '山东', '江苏']}
        if region_data:
            max_region = max(region_data.items(), key=lambda x: x[1])
            result['地域(看播)'] = f"{max_region[0]}-{round(max_region[1] * 100, 1)}%"

        # 看播-手机价格：找到占比最大的
        phone_data = {k: v for k, v in watch_data.items() if k in ['0-1999', '2000-3999', '4000-6999', '7000-8999', '9000以上']}
        if phone_data:
            max_phone = max(phone_data.items(), key=lambda x: x[1])
            result['手机价格(看播)'] = f"{max_phone[0]}-{round(max_phone[1] * 100, 1)}%"

        # 看播-活跃人群：找到占比最大的
        crowd_data = {k: v for k, v in watch_data.items() if k in ['小镇青年', '小镇中老年', 'Z世代', '精致妈妈', '新锐白领', '资深中产', '都市蓝领', '都市银发']}
        if crowd_data:
            max_crowd = max(crowd_data.items(), key=lambda x: x[1])
            result['活跃人群(看播)'] = f"{max_crowd[0]}-{round(max_crowd[1] * 100, 1)}%"

        # 购买-性别
        gender_data = {k: v for k, v in pay_data.items() if k in ['男', '女']}
        if gender_data:
            max_gender = max(gender_data.items(), key=lambda x: x[1])
            result['性别(购买)'] = f"{max_gender[0]}-{round(max_gender[1] * 100, 1)}%"

        # 购买-年龄
        age_data = {k: v for k, v in pay_data.items() if k in ['18-24', '25-30', '31-35', '36-40', '41-45', '46-50', '50+']}
        if age_data:
            max_age = max(age_data.items(), key=lambda x: x[1])
            result['年龄(购买)'] = f"{max_age[0]}岁-{round(max_age[1] * 100, 1)}%"

        # 购买-地域
        region_data = {k: v for k, v in pay_data.items() if k in ['河南', '河北', '广东', '山东', '江苏']}
        if region_data:
            max_region = max(region_data.items(), key=lambda x: x[1])
            result['地域(购买)'] = f"{max_region[0]}-{round(max_region[1] * 100, 1)}%"

        # 购买-手机价格
        phone_data = {k: v for k, v in pay_data.items() if k in ['0-1999', '2000-3999', '4000-6999', '7000-8999', '9000以上']}
        if phone_data:
            max_phone = max(phone_data.items(), key=lambda x: x[1])
            result['手机价格(购买)'] = f"{max_phone[0]}-{round(max_phone[1] * 100, 1)}%"

        # 购买-活跃人群
        crowd_data = {k: v for k, v in pay_data.items() if k in ['小镇青年', '小镇中老年', 'Z世代', '精致妈妈', '新锐白领', '资深中产', '都市蓝领', '都市银发']}
        if crowd_data:
            max_crowd = max(crowd_data.items(), key=lambda x: x[1])
            result['活跃人群(购买)'] = f"{max_crowd[0]}-{round(max_crowd[1] * 100, 1)}%"

        # 添加详细比例数据（与人群画像.xlsx列11-32对应，只使用购买用户）
        # 购买-性别详细
        result['男'] = pay_data.get('男', 0)
        result['女'] = pay_data.get('女', 0)
        # 购买-年龄详细
        for age in ['18-24', '25-30', '31-35', '36-40', '41-45', '46-50', '50+']:
            result[age] = pay_data.get(age, 0)
        # 购买-地域详细
        for region in ['河南', '河北', '广东', '山东', '江苏']:
            result[region] = pay_data.get(region, 0)
        # 购买-活跃人群详细
        result['小镇青年'] = pay_data.get('小镇青年', 0)
        result['小镇中老年'] = pay_data.get('小镇中老年', 0)
        result['Z世代'] = pay_data.get('Z世代', 0)
        result['精致妈妈'] = pay_data.get('精致妈妈', 0)
        result['新锐白领'] = pay_data.get('新锐白领', 0)
        result['资深中产'] = pay_data.get('资深中产', 0)
        result['都市蓝领'] = pay_data.get('都市蓝领', 0)
        result['都市银发'] = pay_data.get('都市银发', 0)

        results.append(result)

    return results


def main():
    # 获取输出目录
    output_dir = r'D:\python project\doudian_live_data\output'
    os.makedirs(output_dir, exist_ok=True)

    # 生成文件名（带时间戳）
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = os.path.join(output_dir, f'直播数据导出_{timestamp}.xlsx')

    # 创建Excel写入器
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:

        # Sheet 1: 直播流量数据
        print("正在查询直播流量数据...")
        flow_data = get_flow_data()
        if flow_data:
            df_flow = pd.DataFrame(flow_data)
            # 重命名列使其更易读
            column_rename = {
                'live_start_day': '直播日期',
                'room_id': '直播间ID',
                'channel_watch_ratio1': '短视频引流-观看占比',
                'channel_pay_ratio1': '短视频引流-支付占比',
                'channel_gpm1': '短视频引流-GPM',
                'channel_watch_ratio2': '其他-观看占比',
                'channel_pay_ratio2': '其他-支付占比',
                'channel_gpm2': '其他-GPM',
                'channel_watch_ratio3': '直播推荐-观看占比',
                'channel_pay_ratio3': '直播推荐-支付占比',
                'channel_gpm3': '直播推荐-GPM',
                'channel_watch_ratio4': '搜索-观看占比',
                'channel_pay_ratio4': '搜索-支付占比',
                'channel_gpm4': '搜索-GPM',
                'channel_watch_ratio5': '关注-观看占比',
                'channel_pay_ratio5': '关注-支付占比',
                'channel_gpm5': '关注-GPM',
                'channel_watch_ratio6': '抖音商城推荐-观看占比',
                'channel_pay_ratio6': '抖音商城推荐-支付占比',
                'channel_gpm6': '抖音商城推荐-GPM',
                'channel_watch_ratio7': '个人主页-观看占比',
                'channel_pay_ratio7': '个人主页-支付占比',
                'channel_gpm7': '个人主页-GPM',
                'channel_watch_ratio8': '头条西瓜-观看占比',
                'channel_pay_ratio9': '头条西瓜-支付占比',
                'channel_gpm8': '头条西瓜-GPM',
                'channel_watch_ratio8': '活动页-观看占比',
                'channel_pay_ratio9': '活动页-支付占比',
                'channel_gpm9': '活动页-GPM'
            }
            df_flow = df_flow.rename(columns=column_rename)
            df_flow.to_excel(writer, sheet_name='直播流量数据', index=False)
            print(f"  直播流量数据: {len(df_flow)} 条")
        else:
            print("  直播流量数据: 无数据")

        # Sheet 2: 直播商品数据
        print("正在查询直播商品数据...")
        product_data = get_product_data()
        if product_data:
            df_product = pd.DataFrame(product_data)
            df_product = df_product.astype("str")
            # 重命名列
            column_rename = {
                'live_date': '直播日期',
                'product_id': '商品ID',
                'link_pay_1': '商品1-支付金额',
                'link_pay_ratio_1': '商品1-支付占比',
                'link_pay_ucnt_ratio_1': '商品1-成交率',
                'link_pay_2': '商品2-支付金额',
                'link_pay_ratio_2': '商品2-支付占比',
                'link_pay_ucnt_ratio_2': '商品2-成交率',
                'link_pay_3': '商品3-支付金额',
                'link_pay_ratio_3': '商品3-支付占比',
                'link_pay_ucnt_ratio_3': '商品3-成交率',
                'link_pay_4': '商品4-支付金额',
                'link_pay_ratio_4': '商品4-支付占比',
                'link_pay_ucnt_ratio_4': '商品4-成交率',
                'link_pay_5': '商品5-支付金额',
                'link_pay_ratio_5': '商品5-支付占比',
                'link_pay_ucnt_ratio_5': '商品5-成交率',
                'link_pay_else': '其他商品-支付金额',
                'link_pay_ratio_else': '其他商品-支付占比',
                'link_pay_ucnt_ratio_else': '其他商品-成交率'
            }
            df_product = df_product.rename(columns=column_rename)
            df_product.to_excel(writer, sheet_name='直播商品数据', index=False)
            print(f"  直播商品数据: {len(df_product)} 条")
        else:
            print("  直播商品数据: 无数据")

        # Sheet 3: 首复购分析
        print("正在查询首复购分析数据...")
        overview_data = get_portrait_overview_data()
        if overview_data:
            df_overview = pd.DataFrame(overview_data)
            column_rename = {
                'begin_date': '日期',
                'first_purchase_pay_amt': '首购-支付金额',
                'first_purchase_pay_ratio': '首购-支付占比',
                'repeat_purchase_pay_amt': '复购-支付金额',
                'repeat_purchase_pay_ratio': '复购-支付占比'
            }
            df_overview = df_overview.rename(columns=column_rename)
            df_overview.to_excel(writer, sheet_name='首复购分析', index=False)
            print(f"  首复购分析: {len(df_overview)} 条")
        else:
            print("  首复购分析: 无数据")

        # Sheet 4: 人群画像
        print("正在查询人群画像数据...")
        portrait_data = get_portrait_info_data()
        if portrait_data:
            # 格式化人群画像数据
            formatted_data = format_portrait_data(portrait_data)
            df_portrait = pd.DataFrame(formatted_data)

            # 按日期排序
            df_portrait = df_portrait.sort_values('日期', ascending=False)

            df_portrait.to_excel(writer, sheet_name='人群画像', index=False)
            print(f"  人群画像: {len(df_portrait)} 条")
        else:
            print("  人群画像: 无数据")

    print(f"\n数据已导出到: {output_file}")
    return output_file


if __name__ == '__main__':
    main()
