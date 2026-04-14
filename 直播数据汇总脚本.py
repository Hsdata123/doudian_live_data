# -*- coding: utf-8 -*-
"""
直播数据汇总脚本
从素材_月度.xlsx读取数据，按要求汇总到直播数据汇总.xlsx
数据来源：
- AIGC数据：来自素材_月度.xlsx（全域素材视频类型 = AIGC动态创意）
- 直播间画面数据：来自数据库表 t_live_room_data
- 其他创意数据：来自数据库表 t_other_creative_data
- 投后数据（净成交金额、净成交订单数）：来自数据库视图 qianchuan_douyin
- 素材数据：来自素材_月度.xlsx（非AIGC的部分）
"""

import pandas as pd
import numpy as np
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from datetime import datetime,timedelta
import os


def read_source_data():
    """读取素材数据源"""
    df = pd.read_excel(r'D:\python project\素材_月度.xlsx', sheet_name='日期明细')
    return df


def read_live_room_data(month_first,yesterday_str):
    """读取直播间画面数据（投后数据）"""
    print("使用数据库表: t_live_room_data (直播间画面数据)")

    import pymysql
    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',
        database='qianchuan_sucai',
        charset='utf8mb4'
    )

    try:
        sql = """
        SELECT
            账号名称,
            日期,
            整体消耗,
            整体成交金额,
            整体成交订单数,
            追投调控消耗,
            追投调控成交金额
        FROM t_live_room_data
        where `日期` between '{}' and '{}' and `账号名称` = '弹动官方旗舰店'
        """.format(month_first,yesterday_str)
        df = pd.read_sql(sql, conn)
        print(f"直播间画面数据共 {len(df)} 条记录")
        return df
    finally:
        conn.close()


def read_other_creative_data(month_first,yesterday_str):
    """读取其他创意数据"""
    print("使用数据库表: t_other_creative_data (其他创意数据)")

    import pymysql
    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',
        database='qianchuan_sucai',
        charset='utf8mb4'
    )

    try:
        sql = """
        SELECT *
        FROM t_other_creative_data
        where `日期` between '{}' and '{}' and `账号名称` = '弹动官方旗舰店'
        """.format(month_first,yesterday_str)
        df = pd.read_sql(sql, conn)
        print(f"其他创意数据共 {len(df)} 条记录")
        return df
    finally:
        conn.close()


def read_post_data(month_first,yesterday_str):
    """读取投后数据（净成交金额、净成交订单数）"""
    print("使用数据库视图: qianchuan_douyin (投后数据)")

    import pymysql
    conn = pymysql.connect(
        host='localhost',
        port=3306,
        user='root',
        password='123456',
        database='qianchuan_sucai',
        charset='utf8mb4'
    )

    try:
        sql = """
        SELECT
            账号名称,
            日期,
            净成交金额,
            净成交订单数
        FROM qianchuan_douyin
        where `日期` between '{}' and '{}' and `账号名称` = '弹动官方旗舰店'
        """.format(month_first,yesterday_str)
        df = pd.read_sql(sql, conn)
        print(f"投后数据共 {len(df)} 条记录")
        return df
    finally:
        conn.close()


def clean_numeric(value):
    """清洗数值字段，处理千分位逗号和百分比"""
    # 防止传入 Series 或 DataFrame
    if isinstance(value, (pd.Series, pd.DataFrame)):
        return value

    # 处理空值
    try:
        if pd.isna(value):
            return 0
    except:
        pass

    if value is None:
        return 0

    # 处理已经是数值类型的情况
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    # 处理字符串
    if isinstance(value, str):
        value = value.replace(',', '').replace('%', '').strip()
        try:
            return float(value)
        except:
            return 0
    return 0


def clean_percent(value):
    """清洗百分比字段，将百分比字符串转为小数（如 2.69% -> 0.0269）"""
    # 处理空值
    if value is None or (hasattr(value, '__iter__') and not isinstance(value, str) and pd.isna(value)):
        return 0
    # 处理已经是数值类型的情况
    if isinstance(value, (int, float, np.integer, np.floating)):
        # 如果是大于1的数，可能是已经是小数形式，也可能是百分比的整数形式
        if value > 1:
            return value / 100
        return value
    # 处理字符串
    if isinstance(value, str):
        value = value.replace(',', '').replace('%', '').strip()
        try:
            return float(value) / 100
        except:
            return 0
    return 0


def process_sheet1(df_material, df_live_room, df_other_creative, df_post_data):
    """
    Sheet1: 投放-数据汇总
    按日期汇总，包含整体、AIGC、直播间画面、素材的消耗和成交数据

    计算逻辑：
    - 整体投放数据 = 素材数据源 + 直播间画面数据源 + 其他创意数据源
    - 整体支付ROI = 整体成交金额 / 整体消耗
    - 净成交ROI = 净成交金额 / 整体消耗（整体成交消耗）

    数据来源：
    - AIGC: 素材文件中 编导 = AIGC
    - 直播间画面: 全域推广数据-投后数据-素材.xlsx
    - 素材（非AIGC）: 素材文件中 编导 != AIGC
    - 其他创意: 全域推广数据-投后数据-素材-其他创意.xlsx
    - 投后数据: 全域推广-投后数据.xlsx（净成交金额、净成交订单数）
    """
    # 确保日期列是日期类型
    df_material['日期'] = pd.to_datetime(df_material['日期'])
    df_live_room['日期'] = pd.to_datetime(df_live_room['日期'])
    df_other_creative['日期'] = pd.to_datetime(df_other_creative['日期'])
    df_post_data['日期'] = pd.to_datetime(df_post_data['日期'])

    # 清洗投后数据数值列
    post_numeric_cols = ['净成交金额', '净成交订单数']
    for col in post_numeric_cols:
        if col in df_post_data.columns:
            # 先去掉千分位逗号，再转换成数值类型，空值填充为0
            df_post_data[col] = df_post_data[col].astype(str).str.replace(',', '', regex=False)
            df_post_data[col] = pd.to_numeric(df_post_data[col], errors='coerce').fillna(0)


    # 清洗数值列
    numeric_cols = [
        '整体消耗', '整体成交金额', '整体成交订单成本',
        '净成交金额', '净成交订单数',
        '追投调控消耗', '追投调控成交金额',
        '基础消耗', '用户实际支付金额', '整体成交订单数'
    ]
    for col in numeric_cols:
        if col in df_material.columns:
            df_material[col] = df_material[col].apply(clean_numeric)
        if col in df_live_room.columns:
            df_live_room[col] = df_live_room[col].apply(clean_numeric)

    # ========== 素材数据源汇总 ==========
    # 素材整体（包含AIGC）- 使用整体消耗字段（已包含追投消耗）
    # 注意：净成交金额和净成交订单数来源于投后数据
    material_all = df_material.groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum',
        '整体成交订单数': 'sum',
        '追投调控消耗': 'sum',
        '追投调控成交金额': 'sum'
    }).reset_index()
    material_all.columns = ['日期','账号名称', '素材整体消耗', '素材整体成交金额', '素材成交订单数',
                          '素材追投消耗', '素材追投成交金额']

    # ========== 投后数据汇总（净成交金额、净成交订单数）==========
    post_agg = df_post_data.groupby(['日期','账号名称']).agg({
        '净成交金额': 'sum',
        '净成交订单数': 'sum'
    }).reset_index()
    post_agg.columns = ['日期','账号名称', '净成交金额', '净成交订单数']

    # 计算AIGC数据（标识：编导=AIGC）
    aigc_df = df_material[df_material['编导'] == 'AIGC'].groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum',
        '追投调控消耗': 'sum',
        '追投调控成交金额': 'sum'
    }).reset_index()
    aigc_df.columns = ['日期','账号名称', 'AIGC消耗', 'AIGC成交金额', 'AIGC追投消耗', 'AIGC追投成交金额']

    # 计算素材数据（非AIGC）- 仅用于素材总消耗/成交的明细展示
    material_only = df_material[df_material['编导'] != 'AIGC'].groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum'
    }).reset_index()
    material_only.columns = ['日期','账号名称', '素材非AIGC消耗', '素材非AIGC成交金额']

    # 素材追投消耗 = 素材整体追投消耗（包含AIGC）
    # 素材追投成交金额 = 素材整体追投成交金额（包含AIGC）
    # 这两个值从material_all中获取

    # ========== 直播间画面数据源汇总 ==========
    # 使用整体消耗字段（已包含追投消耗）
    # 注意：净成交金额和净成交订单数来源于投后数据
    # 在groupby之前先将数值列转换成数值类型，空值填充为0
    live_room_numeric_cols = ['整体消耗', '整体成交金额', '整体成交订单数', '追投调控消耗', '追投调控成交金额']
    for col in live_room_numeric_cols:
        if col in df_live_room.columns:
            # 先去掉千分位逗号，再转换成数值类型，空值填充为0
            df_live_room[col] = df_live_room[col].astype(str).str.replace(',', '', regex=False)
            df_live_room[col] = pd.to_numeric(df_live_room[col], errors='coerce').fillna(0)

    live_room = df_live_room.groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum',
        '整体成交订单数': 'sum',
        '追投调控消耗': 'sum',
        '追投调控成交金额': 'sum'
    }).reset_index()
    live_room.columns = ['日期','账号名称', '直播间画面整体消耗', '直播间画面成交金额', '直播间画面成交订单数',
                        '直播间画面追投消耗', '直播间画面追投成交金额']

    # ========== 其他创意数据源汇总 ==========
    # 清洗其他创意的数值列 - 先转换成数值类型，空值填充为0
    other_numeric_cols = ['整体成交金额', '整体成交订单数']
    for col in other_numeric_cols:
        if col in df_other_creative.columns:
            # 先去掉千分位逗号，再转换成数值类型，空值填充为0
            df_other_creative[col] = df_other_creative[col].astype(str).str.replace(',', '', regex=False)
            df_other_creative[col] = pd.to_numeric(df_other_creative[col], errors='coerce').fillna(0)

    other_creative = df_other_creative.groupby(['日期','账号名称']).agg({
        '整体成交金额': 'sum',
        '整体成交订单数': 'sum'
    }).reset_index()
    other_creative.columns = ['日期','账号名称', '其他创意成交金额', '其他创意成交订单数']

    # ========== 合并数据 ==========
    result = material_all.merge(live_room, on=['日期','账号名称'], how='left')
    result = result.merge(aigc_df, on=['日期','账号名称'], how='left')
    result = result.merge(material_only, on=['日期','账号名称'], how='left')
    result = result.merge(other_creative, on=['日期','账号名称'], how='left')
    result = result.merge(post_agg, on=['日期','账号名称'], how='left')

    # 填充缺失值为0
    result = result.fillna(0)

    # ========== 计算整体数据（素材数据源 + 直播间画面数据源 + 其他创意）==========
    # 整体消耗 = 素材整体消耗 + 直播间画面整体消耗（不包含其他创意）
    result['整体消耗'] = result['素材整体消耗'] + result['直播间画面整体消耗']
    # 整体成交金额 = 素材成交金额 + 直播间画面成交金额 + 其他创意成交金额
    result['整体成交金额'] = result['素材整体成交金额'] + result['直播间画面成交金额'] + result['其他创意成交金额']
    # 整体成交订单成本 = 整体消耗 / (素材成交订单数 + 直播间画面成交订单数 + 其他创意成交订单数)
    result['整体成交订单成本'] = result.apply(
        lambda x: x['整体消耗'] / (x['素材成交订单数'] + x['直播间画面成交订单数'] + x['其他创意成交订单数']) if (x['素材成交订单数'] + x['直播间画面成交订单数'] + x['其他创意成交订单数']) > 0 else 0, axis=1)
    # 净成交金额 = 投后数据的净成交金额
    result['净成交金额'] = result['净成交金额']
    # 净成交订单成本 = 整体消耗 / 投后数据的净成交订单数
    result['净成交订单成本'] = result.apply(
        lambda x: x['整体消耗'] / x['净成交订单数'] if x['净成交订单数'] > 0 else 0, axis=1)

    # 整体支付ROI = 整体成交金额 / 整体消耗
    result['整体支付ROI'] = result.apply(
        lambda x: x['整体成交金额'] / x['整体消耗'] if x['整体消耗'] > 0 else 0, axis=1)

    # 净成交ROI = 净成交金额 / 整体消耗（整体成交消耗）
    result['净成交ROI'] = result.apply(
        lambda x: x['净成交金额'] / x['整体消耗'] if x['整体消耗'] > 0 else 0, axis=1)

    # 直播间画面ROI = 直播间画面成交金额/直播间画面整体消耗
    result['直播间画面ROI'] = result.apply(
        lambda x: x['直播间画面成交金额'] / x['直播间画面整体消耗'] if x['直播间画面整体消耗'] > 0 else 0, axis=1)
    
    # 素材ROI = 素材整体成交金额/素材整体消耗
    result['素材ROI'] = result.apply(
        lambda x: x['素材整体成交金额'] / x['素材整体消耗'] if x['素材整体消耗'] > 0 else 0, axis=1)
    


    # 追投相关 = 素材追投 + 直播间画面追投
    result['追投总消耗'] = result['素材追投消耗'] + result['直播间画面追投消耗']
    result['追投总成交金额'] = result['素材追投成交金额'] + result['直播间画面追投成交金额']
    result['追投消耗占比'] = result.apply(
        lambda x: x['追投总消耗'] / x['整体消耗'] if x['整体消耗'] > 0 else 0, axis=1)
    result['追投成交金额占比'] = result.apply(
        lambda x: x['追投总成交金额'] / x['整体成交金额'] if x['整体成交金额'] > 0 else 0, axis=1)

    # 追投ROI = 追投成交金额 / 追投消耗
    result['追投ROI'] = result.apply(
        lambda x: x['追投总成交金额'] / x['追投总消耗'] if x['追投总消耗'] > 0 else 0, axis=1)

    # ========== 直播间画面数据 ==========
    result['直播间画面总消耗'] = result['直播间画面整体消耗']
    result['直播间画面总消耗占比'] = result.apply(
        lambda x: x['直播间画面整体消耗'] / x['整体消耗'] if x['整体消耗'] > 0 else 0, axis=1)

    result['直播间画面总成交金额'] = result['直播间画面成交金额']
    result['直播间画面总成交金额占比'] = result.apply(
        lambda x: x['直播间画面成交金额'] / x['整体成交金额'] if x['整体成交金额'] > 0 else 0, axis=1)

    # 画面追投
    result['画面追投消耗'] = result['直播间画面追投消耗']
    result['画面追投消耗占比'] = result.apply(
        lambda x: x['直播间画面追投消耗'] / x['追投总消耗'] if x['追投总消耗'] > 0 else 0, axis=1)
    result['画面追投成交金额'] = result['直播间画面追投成交金额']
    result['画面追投成交金额占比'] = result.apply(
        lambda x: x['直播间画面追投成交金额'] / x['追投总成交金额'] if x['追投总成交金额'] > 0 else 0, axis=1)
    
    # 画面追投ROI = 画面追投整体成交金额/画面追投整体消耗
    result['画面追投ROI'] = result.apply(
        lambda x: x['直播间画面追投成交金额'] / x['画面追投消耗'] if x['画面追投消耗'] > 0 else 0, axis=1)

    # ========== 素材数据（包含AIGC）==========
    # 素材总消耗 = 素材整体消耗（包含AIGC）
    result['素材总消耗'] = result['素材整体消耗']
    result['素材总消耗占比'] = result.apply(
        lambda x: x['素材整体消耗'] / x['整体消耗'] if x['整体消耗'] > 0 else 0, axis=1)

    # 素材总成交金额 = 素材整体成交金额（包含AIGC）
    result['素材总成交金额'] = result['素材整体成交金额']
    result['素材总成交金额占比'] = result.apply(
        lambda x: x['素材整体成交金额'] / x['整体成交金额'] if x['整体成交金额'] > 0 else 0, axis=1)

    # 素材追投消耗 = 素材追投消耗（包含AIGC）
    result['素材追投消耗'] = result['素材追投消耗']
    result['素材追投消耗占比'] = result.apply(
        lambda x: x['素材追投消耗'] / x['追投总消耗'] if x['追投总消耗'] > 0 else 0, axis=1)

    # 素材追投成交金额 = 素材追投成交金额（包含AIGC）
    result['素材追投成交金额'] = result['素材追投成交金额']
    result['素材追投成交金额占比'] = result.apply(
        lambda x: x['素材追投成交金额'] / x['追投总成交金额'] if x['追投总成交金额'] > 0 else 0, axis=1)

    # 素材追投ROI = 素材追投整体成交金额/素材追投整体消耗
    result['素材追投ROI'] = result.apply(
        lambda x: x['素材追投成交金额'] / x['素材追投消耗'] if x['素材追投消耗'] > 0 else 0, axis=1)

    # ========== AIGC数据 ==========
    # AIGC消耗占比（相对于当天素材消耗）
    result['AIGC消耗占比'] = result.apply(
        lambda x: x['AIGC消耗'] / x['素材整体消耗'] if x['素材整体消耗'] > 0 else 0, axis=1)
    result['AIGC成交占比'] = result.apply(
        lambda x: x['AIGC成交金额'] / x['素材整体成交金额'] if x['素材整体成交金额'] > 0 else 0, axis=1)

    # aigcROI = aigc整体成交金额/aigc整体消耗
    result['AIGCROI'] = result.apply(
        lambda x: x['AIGC成交金额'] / x['AIGC消耗'] if x['AIGC消耗'] > 0 else 0, axis=1)
    # 格式化日期
    result['日期'] = result['日期'].dt.strftime('%Y-%m-%d')

    return result


def process_sheet2(df, df_live_room):
    """
    Sheet2: 素材1-数据汇总
    按日期汇总，包含整体素材数据（包含AIGC）、AIGC数据（编导=AIGC）、前10条素材数据（不包含AIGC）

    注意：整体素材数据包含AIGC，AIGC单独列出
    df: 素材数据
    df_live_room: 直播间画面数据
    """
    # 确保日期列是日期类型
    df['日期'] = pd.to_datetime(df['日期'])
    df_live_room['日期'] = pd.to_datetime(df_live_room['日期'])

    # 清洗直播间画面数据
    live_room_cols = ['整体消耗', '整体成交金额']
    for col in live_room_cols:
        if col in df_live_room.columns:
            df_live_room[col] = df_live_room[col].apply(clean_numeric)

    # 汇总直播间画面数据
    live_room_agg = df_live_room.groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum'
    }).reset_index()
    live_room_agg.columns = ['日期','账号名称', '直播间画面消耗', '直播间画面成交金额']

    # 清洗数值列
    numeric_cols = [
        '整体消耗', '整体成交金额',
        '追投调控消耗', '追投调控成交金额',
        '视频播放数', '整体点击次数', '整体成交订单数'
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].apply(clean_numeric)

    # 整体素材数据（包含AIGC）
    overall = df.groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum',
        '整体点击次数': 'sum',
        '视频播放数': 'sum',
        '整体成交订单数': 'sum',
        '追投调控消耗': 'sum',
        '追投调控成交金额': 'sum'
    }).reset_index()
    overall.columns = ['日期','账号名称', '素材整体消耗', '整体成交金额', '整体点击次数', '视频播放数', '整体成交订单数',
                      '追投消耗', '追投成交金额']

    # AIGC数据（标识：编导=AIGC）
    aigc_df = df[df['编导'] == 'AIGC'].groupby(['日期','账号名称']).agg({
        '整体消耗': 'sum',
        '整体成交金额': 'sum',
        '整体点击次数': 'sum',
        '视频播放数': 'sum',
        '整体成交订单数': 'sum',
        '追投调控消耗': 'sum',
        '追投调控成交金额': 'sum'
    }).reset_index()
    aigc_df.columns = ['日期','账号名称', 'aigc消耗', 'aigc成交金额', 'aigc点击次数', 'aigc播放数', 'aigc成交订单数',
                      'aigc追投消耗', 'aigc追投成交金额']

    # 前10条素材数据（不包含AIGC，编导!=AIGC）
    # 按日期和消耗排序，取前10
    non_aigc = df[df['编导'] != 'AIGC'].copy()
    top10_list = []
    for (date, account), group in non_aigc.groupby(['日期', '账号名称']):
        top10 = group.nlargest(10, '整体消耗')
        top10_list.append(top10)

    if top10_list:
        top10_df = pd.concat(top10_list, ignore_index=True)
        top10_agg = top10_df.groupby(['日期','账号名称']).agg({
            '整体消耗': 'sum',
            '整体成交金额': 'sum',
            '整体点击次数': 'sum',
            '视频播放数': 'sum',
            '整体成交订单数': 'sum'
        }).reset_index()
        top10_agg.columns = ['日期','账号名称', '前10条总消耗', '前10条成交金额', '前10条点击次数', '前10条播放数', '前10条成交订单数']
    else:
        top10_agg = pd.DataFrame(columns=['日期','账号名称', '前10条总消耗', '前10条成交金额', '前10条点击次数', '前10条播放数', '前10条成交订单数'])

    # 其余素材数据 - 按日期分别计算（排除该日期的前10条）

    if top10_list and len(non_aigc) > 0:
        other_list = []
        # 为每个 (日期,账号) 构建该组 top10 的素材ID集合
        top10_ids_per_group = {}
        for (date, account), group in non_aigc.groupby(['日期', '账号名称']):
            top10_ids = set(group.nlargest(10, '整体消耗')['素材ID'].unique())
            top10_ids_per_group[(date, account)] = top10_ids

        # 遍历每一行，判断是否属于对应组的 top10
        for idx, row in non_aigc.iterrows():
            date = row['日期']
            account = row['账号名称']
            key = (date, account)
            if key in top10_ids_per_group and row['素材ID'] in top10_ids_per_group[key]:
                continue  # 是 top10，跳过
            other_list.append(row)

        if other_list:
            other_df = pd.DataFrame(other_list)
            # 按 日期+账号 聚合其余素材
            other_agg = other_df.groupby(['日期', '账号名称']).agg({
                '整体消耗': 'sum',
                '整体成交金额': 'sum',
                '追投调控消耗': 'sum',
                '追投调控成交金额': 'sum'
            }).reset_index()
            other_agg.columns = ['日期','账号名称', '其余总消耗', '其余成交金额', '其余追投消耗', '其余追投成交金额']
        else:
            other_agg = pd.DataFrame(columns=['日期','账号名称', '其余总消耗', '其余成交金额', '其余追投消耗', '其余追投成交金额'])
    else:
        other_agg = pd.DataFrame(columns=['日期','账号名称', '其余总消耗', '其余成交金额', '其余追投消耗', '其余追投成交金额'])

    # 合并数据
    result = overall.merge(aigc_df, on=['日期','账号名称'], how='left')
    result = result.merge(top10_agg, on=['日期','账号名称'], how='left')
    result = result.merge(other_agg, on=['日期','账号名称'], how='left')
    result = result.merge(live_room_agg, on=['日期','账号名称'], how='left')

    # 填充缺失值
    result = result.fillna(0)

    # 计算点击率（点击率 = 点击次数 / 播放数）
    result['整体点击率'] = result.apply(
        lambda x: x['整体点击次数'] / x['视频播放数'] if x['视频播放数'] > 0 else 0, axis=1)
    result['整体转化率'] = result.apply(
        lambda x: x['整体成交订单数'] / x['视频播放数'] if x['视频播放数'] > 0 else 0, axis=1)

    # AIGC点击率和转化率
    result['aigc点击率'] = result.apply(
        lambda x: x['aigc点击次数'] / x['aigc播放数'] if x['aigc播放数'] > 0 else 0, axis=1)
    result['aigc转化率'] = result.apply(
        lambda x: x['aigc成交订单数'] / x['aigc播放数'] if x['aigc播放数'] > 0 else 0, axis=1)

    # 前10条点击率和转化率
    result['前10条点击率'] = result.apply(
        lambda x: x['前10条点击次数'] / x['前10条播放数'] if x['前10条播放数'] > 0 else 0, axis=1)
    result['前10条转化率'] = result.apply(
        lambda x: x['前10条成交订单数'] / x['前10条播放数'] if x['前10条播放数'] > 0 else 0, axis=1)

    # 计算消耗占比和成交金额占比（相对于素材+直播间画面）
    result['素材+直播间总消耗'] = result['素材整体消耗'] + result['直播间画面消耗']
    result['素材+直播间总成交金额'] = result['整体成交金额'] + result['直播间画面成交金额']
    result['整体消耗占比'] = result.apply(
        lambda x: x['素材整体消耗'] / x['素材+直播间总消耗'] if x['素材+直播间总消耗'] > 0 else 0, axis=1)
    result['整体成交金额占比'] = result.apply(
        lambda x: x['整体成交金额'] / x['素材+直播间总成交金额'] if x['素材+直播间总成交金额'] > 0 else 0, axis=1)

    # 计算ROI（ROI = 成交金额 / 消耗）
    result['整体支付roi'] = result.apply(
        lambda x: x['整体成交金额'] / x['素材整体消耗'] if x['素材整体消耗'] > 0 else 0, axis=1)
    result['追投支付roi'] = result.apply(
        lambda x: x['追投成交金额'] / x['追投消耗'] if x['追投消耗'] > 0 else 0, axis=1)
    result['aigc_roi'] = result.apply(
        lambda x: x['aigc成交金额'] / x['aigc消耗'] if x['aigc消耗'] > 0 else 0, axis=1)
    result['aigc追投roi'] = result.apply(
        lambda x: x['aigc追投成交金额'] / x['aigc追投消耗'] if x['aigc追投消耗'] > 0 else 0, axis=1)
    result['前10条roi'] = result.apply(
        lambda x: x['前10条成交金额'] / x['前10条总消耗'] if x['前10条总消耗'] > 0 else 0, axis=1)



    # 添加素材总消耗（等于素材整体消耗 - AIGC消耗 = 非AIGC消耗）
    result['素材总消耗'] = result['素材整体消耗'] - result['aigc消耗']
    result['素材总成交金额'] = result['整体成交金额'] - result['aigc成交金额']


    # 计算占比
    # 追投消耗右边的占比 = 追投消耗 / 素材整体消耗
    result['占比'] = result.apply(
        lambda x: x['追投消耗'] / x['素材整体消耗'] if x['素材整体消耗'] > 0 else 0, axis=1)
    # 追投成交金额右边的占比 = 追投成交金额 / 整体成交金额
    result['占比.1'] = result.apply(
        lambda x: x['追投成交金额'] / x['整体成交金额'] if x['整体成交金额'] > 0 else 0, axis=1)
    result['消耗占比'] = result.apply(
        lambda x: x['aigc消耗'] / x['素材整体消耗'] if x['素材整体消耗'] > 0 else 0, axis=1)
    result['成交占比'] = result.apply(
        lambda x: x['aigc成交金额'] / x['整体成交金额'] if x['整体成交金额'] > 0 else 0, axis=1)
    result['占比1'] = result.apply(
        lambda x: x['前10条总消耗'] / x['素材总消耗'] if x['素材总消耗'] > 0 else 0, axis=1)
    result['占比2'] = result.apply(
        lambda x: x['其余总消耗'] / x['素材总消耗'] if x['素材总消耗'] > 0 else 0, axis=1)
    result['占比3'] = result.apply(
        lambda x: x['前10条成交金额'] / x['素材总成交金额'] if x['素材总成交金额'] > 0 else 0, axis=1)
    result['占比4'] = result.apply(
        lambda x: x['其余成交金额'] / x['素材总成交金额'] if x['素材总成交金额'] > 0 else 0, axis=1)



    # 格式化日期
    result['日期'] = result['日期'].dt.strftime('%Y-%m-%d')

    return result


def write_to_excel(sheet1_data, sheet2_data):
    """写入Excel文件"""
    output_dir = r'D:\python project\doudian_live_data\output'
    output_path = rf'{output_dir}\直播数据汇总_v2.xlsx'
    template_path = r'D:\python project\doudian_live_data\input\直播数据汇总_v2.xlsx'

    # 确保output目录存在
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 加载现有工作簿作为模板
    wb = load_workbook(template_path)

    # Sheet1: 投放-数据汇总
    ws1 = wb['投放-数据汇总']
    # 清空现有数据（保留前3行表头）
    for row in range(4, ws1.max_row + 1):
        for col in range(1, ws1.max_column + 1):
            ws1.cell(row, col).value = None

    # 写入数据
    headers1 = [
        '日期', '整体消耗', '整体支付roi', '整体成交金额', '整体成交订单成本',
        '净成交roi', '净成交金额', '净成交订单成本',
        '追投总消耗', '追投消耗占比', '追投成交金额', '追投成交金额占比', '追投roi',
        '直播间画面\n总消耗', '直播间画面\n总消耗占比', '素材总消耗', '素材总消耗\n占比',
        'aigc消耗', 'aigc消耗占比\n（素材对比）',
        '直播间画面\n总成交金额', '直播间画面\n总成交金额占比', '素材总成交金额', '素材总成交金额占比',
        'aigc成交金额', 'aigc成交金额\n（素材对比）',
        '追投总消耗', '追投总消耗占比', '画面追投消耗', '画面追投消耗占比',
        '素材追投消耗', '素材追投消耗占比',
        '追投总成交金额', '追投总成交金额占比', '画面追投成交金额', '画面追投成交金额占比',
        '素材追投成交金额', '素材追投成交金额占比','账号名称'
    ]

    # 写入表头（第3行已经有了）
    for col, header in enumerate(headers1, 1):
        ws1.cell(3, col, header)

    # 写入数据
    for row_idx, row in sheet1_data.iterrows():
        row_num = row_idx + 4
        ws1.cell(row_num, 1, row['日期'])
        ws1.cell(row_num, 2, row['整体消耗'])
        ws1.cell(row_num, 3, row['整体支付ROI'])
        ws1.cell(row_num, 4, row['整体成交金额'])
        ws1.cell(row_num, 5, row['整体成交订单成本'])
        ws1.cell(row_num, 6, row['净成交ROI'])
        ws1.cell(row_num, 7, row['净成交金额'])
        ws1.cell(row_num, 8, row['净成交订单成本'])
        ws1.cell(row_num, 9, row['追投总消耗'])
        ws1.cell(row_num, 10, f"{row['追投消耗占比']:.2%}")
        ws1.cell(row_num, 11, row['追投总成交金额'])
        ws1.cell(row_num, 12, f"{row['追投成交金额占比']:.2%}")
        ws1.cell(row_num, 13, row['追投ROI'])

        ws1.cell(row_num, 14, row['直播间画面总消耗'])
        ws1.cell(row_num, 15, row['直播间画面总成交金额'])  
        ws1.cell(row_num, 16, row['直播间画面ROI'])
        ws1.cell(row_num, 17, row['素材总消耗'])
        ws1.cell(row_num, 18, row['素材总成交金额'])
        ws1.cell(row_num, 19, row['素材ROI'])
        ws1.cell(row_num, 20, row['AIGC消耗'])
        ws1.cell(row_num, 21, row['AIGC成交金额'])
        ws1.cell(row_num, 22, row['AIGCROI'])
        ws1.cell(row_num, 23, f"{row['直播间画面总消耗占比']:.2%}")
        ws1.cell(row_num, 24, f"{row['素材总消耗占比']:.2%}")
        ws1.cell(row_num, 25, f"{row['AIGC消耗占比']:.2%}")
        ws1.cell(row_num, 26, f"{row['直播间画面总成交金额占比']:.2%}")
        ws1.cell(row_num, 27, f"{row['素材总成交金额占比']:.2%}")
        ws1.cell(row_num, 28, f"{row['AIGC成交占比']:.2%}")
        ws1.cell(row_num, 29, row['追投总消耗'])
        ws1.cell(row_num, 30, row['追投总成交金额'])
        ws1.cell(row_num, 31, row['追投ROI'])
        ws1.cell(row_num, 32, row['画面追投消耗'])
        ws1.cell(row_num, 33, row['画面追投成交金额'])
        ws1.cell(row_num, 34, row['画面追投ROI'])
        ws1.cell(row_num, 35, row['素材追投消耗'])
        ws1.cell(row_num, 36, row['素材追投成交金额'])
        ws1.cell(row_num, 37, row['素材追投ROI'])  
        ws1.cell(row_num, 38, f"{row['追投消耗占比']:.2%}")
        ws1.cell(row_num, 39, f"{row['画面追投消耗占比']:.2%}")
        ws1.cell(row_num, 40, f"{row['素材追投消耗占比']:.2%}")
        ws1.cell(row_num, 41, f"{row['追投成交金额占比']:.2%}")
        ws1.cell(row_num, 42, f"{row['画面追投成交金额占比']:.2%}")
        ws1.cell(row_num, 43, f"{row['素材追投成交金额占比']:.2%}")
        ws1.cell(row_num, 44, row['账号名称'])

    # Sheet2: 素材1-数据汇总
    ws2 = wb['素材1-数据汇总']
    # 清空现有数据
    for row in range(4, ws2.max_row + 1):
        for col in range(1, ws2.max_column + 1):
            ws2.cell(row, col).value = None

    # 写入数据
    for row_idx, row in sheet2_data.iterrows():
        row_num = row_idx + 4
        ws2.cell(row_num, 1, row['日期'])
        ws2.cell(row_num, 2, row['素材整体消耗'])
        ws2.cell(row_num, 3, row['整体支付roi'])
        ws2.cell(row_num, 4, row['整体成交金额'])
        ws2.cell(row_num, 5, f"{row['整体点击率']:.2%}")
        ws2.cell(row_num, 6, f"{row['整体转化率']:.2%}")
        ws2.cell(row_num, 7, row['整体成交金额占比'])
        ws2.cell(row_num, 8, row['整体消耗占比'])
        ws2.cell(row_num, 9, row['追投消耗'])
        ws2.cell(row_num, 10, f"{row['占比']:.2%}")
        ws2.cell(row_num, 11, row['追投成交金额'])
        ws2.cell(row_num, 12, f"{row['占比.1']:.2%}")
        ws2.cell(row_num, 13, row['追投支付roi'])
        ws2.cell(row_num, 14, row['aigc消耗'])
        ws2.cell(row_num, 15, f"{row['消耗占比']:.2%}")
        ws2.cell(row_num, 16, row['aigc_roi'])
        ws2.cell(row_num, 17, row['aigc成交金额'])
        ws2.cell(row_num, 18, f"{row['成交占比']:.2%}")
        ws2.cell(row_num, 19, f"{row['前10条点击率']:.2%}" if row['前10条点击率'] > 0 else 0)
        ws2.cell(row_num, 20, f"{row['前10条转化率']:.2%}" if row['前10条转化率'] > 0 else 0)
        ws2.cell(row_num, 21, row['素材总消耗'])
        ws2.cell(row_num, 22, row['前10条总消耗'])
        ws2.cell(row_num, 23, f"{row['占比1']:.2%}")
        ws2.cell(row_num, 24, row['其余总消耗'])
        ws2.cell(row_num, 25, f"{row['占比2']:.2%}")
        ws2.cell(row_num, 26, row['前10条成交金额'])
        ws2.cell(row_num, 27, f"{row['占比3']:.2%}")
        ws2.cell(row_num, 28, row['其余成交金额'])
        ws2.cell(row_num, 29, f"{row['占比4']:.2%}")
        ws2.cell(row_num, 30, row['账号名称'])
    # 保存
    wb.save(output_path)
    print(f"数据已写入: {output_path}")


def main():
    month_first = (datetime.now()-timedelta(days=2)).strftime("%Y-%m-01")
    yesterday = datetime.now()-timedelta(days=1)
    yesterday_str = yesterday.strftime("%Y-%m-%d")
    print("开始处理直播数据汇总...",month_first)

    # 读取素材数据源
    print("读取素材数据源...")
    df_material = read_source_data()
    print(f"素材数据共 {len(df_material)} 条记录")

    # 读取直播间画面数据（投后数据）
    print("读取直播间画面数据...")
    df_live_room = read_live_room_data(month_first,yesterday_str)
    print(f"直播间画面数据共 {len(df_live_room)} 条记录")

    # 读取其他创意数据
    print("读取其他创意数据...")
    df_other_creative = read_other_creative_data(month_first,yesterday_str)
    print(f"其他创意数据共 {len(df_other_creative)} 条记录")

    # 读取投后数据（净成交金额、净成交订单数）
    print("读取投后数据...")
    df_post_data = read_post_data(month_first,yesterday_str)
    print(f"投后数据共 {len(df_post_data)} 条记录")

    # 处理Sheet1（需要四个数据源：素材、直播间画面、其他创意、投后数据）
    print("处理Sheet1: 投放-数据汇总...")
    sheet1_data = process_sheet1(df_material, df_live_room, df_other_creative, df_post_data)
    print(f"Sheet1 共 {len(sheet1_data)} 条记录")

    # 处理Sheet2（需要素材数据+直播间画面数据）
    print("处理Sheet2: 素材1-数据汇总...")
    sheet2_data = process_sheet2(df_material, df_live_room)
    print(f"Sheet2 共 {len(sheet2_data)} 条记录")

    # 写入Excel
    print("写入Excel文件...")
    write_to_excel(sheet1_data, sheet2_data)

    print("处理完成!")


if __name__ == '__main__':
    main()
