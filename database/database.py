# -*- coding: utf-8 -*-
"""
抖音直播数据存储模块

将解析后的数据写入MySQL数据库。
"""

import pymysql
from pymysql import cursors
from dbutils.pooled_db import PooledDB
from typing import Dict, List, Any, Optional
from datetime import datetime
import yaml
import os


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, config_path: str = None):
        """
        初始化数据库管理器

        Args:
            config_path: 配置文件路径
        """
        # 获取项目根目录
        if config_path is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(project_root, "config", "config.yaml")
        self.config = self._load_config(config_path)
        self.pool = None
        self._init_pool()

    def _load_config(self, config_path: str) -> Dict:
        """
        加载配置文件

        Args:
            config_path: 配置文件路径

        Returns:
            配置字典
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config.get('database', {})
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return {}

    def _init_pool(self):
        """初始化数据库连接池"""
        try:
            self.pool = PooledDB(
                creator=pymysql,
                maxconnections=10,
                mincached=2,
                maxcached=5,
                blocking=True,
                host=self.config.get('host', 'localhost'),
                port=self.config.get('port', 3306),
                user=self.config.get('username', 'root'),
                password=self.config.get('password', ''),
                database=self.config.get('database', 'doudian_live'),
                charset=self.config.get('charset', 'utf8mb4'),
                cursorclass=cursors.DictCursor
            )
            print("数据库连接池初始化成功")
        except Exception as e:
            print(f"数据库连接池初始化失败: {e}")

    def get_connection(self) -> Optional[pymysql.Connection]:
        """
        获取数据库连接

        Returns:
            数据库连接对象
        """
        if self.pool:
            return self.pool.connection()
        return None

    def init_tables(self):
        """初始化数据库表结构"""
        tables = [
            self._get_live_base_info_table_sql(),
            self._get_core_data_table_sql(),
            self._get_flow_distribution_table_sql(),
            self._get_anchor_lidar_table_sql(),
            self._get_products_table_sql(),
            self._get_portrait_info_table_sql(),
            self._get_portrait_overview_table_sql()
        ]

        conn = self.get_connection()
        if not conn:
            print("获取数据库连接失败")
            return

        try:
            with conn.cursor() as cursor:
                for table_sql in tables:
                    cursor.execute(table_sql)
            conn.commit()
            print("数据库表初始化成功")
        except Exception as e:
            print(f"初始化数据库表失败: {e}")
            conn.rollback()
        finally:
            conn.close()

    def _get_live_base_info_table_sql(self) -> str:
        """获取直播间基础信息表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS live_base_info (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            live_status INT DEFAULT NULL COMMENT '直播状态',
            nickname VARCHAR(128) DEFAULT NULL COMMENT '主播昵称',
            avatar_uri VARCHAR(512) DEFAULT NULL COMMENT '头像URL',
            app_platform VARCHAR(32) DEFAULT NULL COMMENT 'APP平台',
            is_ecom_room TINYINT(1) DEFAULT 0 COMMENT '是否电商直播间',
            is_self TINYINT(1) DEFAULT 0 COMMENT '是否本人',
            live_start_time DATETIME DEFAULT NULL COMMENT '直播开始时间',
            live_end_time DATETIME DEFAULT NULL COMMENT '直播结束时间',
            live_start_ts BIGINT DEFAULT 0 COMMENT '直播开始时间戳',
            live_end_ts BIGINT DEFAULT 0 COMMENT '直播结束时间戳',
            server_cur_time DATETIME DEFAULT NULL COMMENT '服务器当前时间',
            account_bind TINYINT(1) DEFAULT 0 COMMENT '是否绑定账号',
            create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_id (room_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='直播间基础信息表';
        """

    def _get_core_data_table_sql(self) -> str:
        """获取核心数据指标表建表SQL（宽表设计）"""
        return """
        CREATE TABLE IF NOT EXISTS core_data (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            pay_amt DECIMAL(20,4) DEFAULT NULL COMMENT '直播间用户支付金额',
            stat_cost DECIMAL(20,4) DEFAULT NULL COMMENT '投放消耗',
            gpm DECIMAL(20,4) DEFAULT NULL COMMENT '千次观看用户支付金额',
            pay_ucnt INT DEFAULT NULL COMMENT '成交人数',
            pay_combo_cnt INT DEFAULT NULL COMMENT '成交件数',
            watch_pay_ucnt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '观看-成交率(人数)',
            product_click_pay_ucnt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '商品点击-成交率(人数)',
            current_cnt INT DEFAULT NULL COMMENT '平均在线人数',
            watch_cnt_show_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '曝光-观看率(次数)',
            avg_watch_duration INT DEFAULT NULL COMMENT '人均观看时长(秒)',
            use_coupon_pay_amt DECIMAL(20,4) DEFAULT NULL COMMENT '消费券引导支付金额',
            coupon_pay_amt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '消费券引导支付占比',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_id (room_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='核心数据指标表';
        """

    def _get_flow_distribution_table_sql(self) -> str:
        """获取流量分布表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS flow_distribution (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            channel_name VARCHAR(64) DEFAULT NULL COMMENT '流量来源名称',
            channel_type VARCHAR(32) DEFAULT NULL COMMENT '流量来源类型(natural/ad)',
            pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '支付金额',
            pay_ratio DECIMAL(10,4) DEFAULT NULL COMMENT '支付占比',
            gpm DECIMAL(20,4) DEFAULT NULL COMMENT '千次观看支付金额',
            watch_ratio DECIMAL(10,4) DEFAULT NULL COMMENT '观看占比',
            data_time DATETIME DEFAULT NULL COMMENT '数据时间',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_channel (room_id, channel_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='流量分布表';
        """

    def _get_anchor_lidar_table_sql(self) -> str:
        """获取主播画像表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS anchor_lidar (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            anchor_id VARCHAR(64) DEFAULT NULL COMMENT '主播ID',
            anchor_name VARCHAR(128) DEFAULT NULL COMMENT '主播名称',
            anchor_img VARCHAR(512) DEFAULT NULL COMMENT '主播头像',
            pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '支付金额',
            avg_pay_amt DECIMAL(20,4) DEFAULT NULL COMMENT '平均支付金额',
            avg_online_cnt DECIMAL(10,4) DEFAULT NULL COMMENT '平均在线人数',
            max_online_cnt INT DEFAULT NULL COMMENT '最高在线人数',
            duration INT DEFAULT NULL COMMENT '直播时长(秒)',
            retention_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '停留率',
            new_fans_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '新粉丝占比',
            exposure_view_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '曝光-观看率',
            exposure_click_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '曝光-点击率',
            view_interaction_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '观看-互动率',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_anchor (room_id, anchor_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='主播画像表';
        """

    def _get_products_table_sql(self) -> str:
        """获取商品数据表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS products (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            product_id VARCHAR(64) DEFAULT NULL COMMENT '商品ID',
            title VARCHAR(512) DEFAULT NULL COMMENT '商品标题',
            image_uri VARCHAR(512) DEFAULT NULL COMMENT '商品图片URL',
            market_price DECIMAL(10,2) DEFAULT NULL COMMENT '市场价',
            pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '支付金额',
            pay_combo_cnt INT DEFAULT NULL COMMENT '成交件数',
            product_click_ucnt INT DEFAULT NULL COMMENT '商品点击人数',
            product_click_pay_ucnt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '商品点击-成交率',
            stock_cnt INT DEFAULT NULL COMMENT '库存数量',
            product_link_index INT DEFAULT NULL COMMENT '商品链接原始顺序索引',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_product (room_id, product_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品数据表';
        """

    def _get_portrait_info_table_sql(self) -> str:
        """获取人群画像表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS portrait_info (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(64) NOT NULL COMMENT '直播间ID',
            distribution_type VARCHAR(32) DEFAULT NULL COMMENT '分布类型(性别/年龄/地域/手机价格/活跃时段)',
            dimension_name VARCHAR(64) DEFAULT NULL COMMENT '维度名称',
            display_name VARCHAR(128) DEFAULT NULL COMMENT '显示名称',
            user_type VARCHAR(16) DEFAULT NULL COMMENT '用户类型(watch/pay)',
            count INT DEFAULT NULL COMMENT '用户数量',
            value DECIMAL(10,6) DEFAULT NULL COMMENT '占比',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_room_dist_dim_user (room_id, distribution_type, dimension_name, user_type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='人群画像表';
        """

    def _get_portrait_overview_table_sql(self) -> str:
        """获取首购复购分析表建表SQL"""
        return """
        CREATE TABLE IF NOT EXISTS portrait_overview (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            date_type VARCHAR(16) DEFAULT NULL COMMENT '日期类型',
            begin_date DATE DEFAULT NULL COMMENT '开始日期',
            end_date DATE DEFAULT NULL COMMENT '结束日期',
            content_type VARCHAR(16) DEFAULT NULL COMMENT '内容类型',
            user_type VARCHAR(32) DEFAULT NULL COMMENT '用户类型(first_purchase/repeat_purchase)',
            pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '用户支付金额',
            pay_amt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '支付金额占比',
            pay_amt_out_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '同期比',
            pay_ucnt INT DEFAULT NULL COMMENT '成交人数',
            avg_pay_user_amt DECIMAL(20,4) DEFAULT NULL COMMENT '客单价',
            pay_cnt INT DEFAULT NULL COMMENT '成交订单数',
            repay_ucnt_ratio DECIMAL(10,6) DEFAULT NULL COMMENT '复购用户复购率',
            new_fans_pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '新增粉丝用户支付金额',
            old_fans_pay_amt DECIMAL(20,2) DEFAULT NULL COMMENT '留存粉丝用户支付金额',
            update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            UNIQUE KEY uk_date_content_user (date_type, begin_date, end_date, content_type, user_type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='首购复购分析表';
        """

    def insert_live_base_info(self, data: List[Dict]) -> int:
        """
        插入直播间基础信息

        Args:
            data: 直播间基础信息列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    # 解析时间字符串
                    live_start_time = item.get('live_start_time')
                    live_end_time = item.get('live_end_time')
                    server_cur_time = item.get('server_cur_time')

                    sql = """
                    INSERT INTO live_base_info
                    (room_id, live_status, nickname, avatar_uri, app_platform,
                     is_ecom_room, is_self, live_start_time, live_end_time,
                     live_start_ts, live_end_ts, server_cur_time, account_bind, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        live_status = VALUES(live_status),
                        nickname = VALUES(nickname),
                        avatar_uri = VALUES(avatar_uri),
                        app_platform = VALUES(app_platform),
                        is_ecom_room = VALUES(is_ecom_room),
                        is_self = VALUES(is_self),
                        live_start_time = VALUES(live_start_time),
                        live_end_time = VALUES(live_end_time),
                        live_start_ts = VALUES(live_start_ts),
                        live_end_ts = VALUES(live_end_ts),
                        server_cur_time = VALUES(server_cur_time),
                        account_bind = VALUES(account_bind),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('live_status'),
                        item.get('nickname', ''),
                        item.get('avatar_uri', ''),
                        item.get('app_platform', ''),
                        1 if item.get('is_ecom_room') else 0,
                        1 if item.get('is_self') else 0,
                        live_start_time,
                        live_end_time,
                        item.get('live_start_ts', 0),
                        item.get('live_end_ts', 0),
                        server_cur_time,
                        1 if item.get('account_bind') else 0,
                        item.get('update_time')
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入live_base_info失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_core_data(self, data: List[Dict]) -> int:
        """
        插入核心数据（宽表格式）

        Args:
            data: 核心数据列表（每条是一个直播间的宽表数据）

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    sql = """
                    INSERT INTO core_data (
                        room_id, pay_amt, stat_cost, gpm, pay_ucnt, pay_combo_cnt,
                        watch_pay_ucnt_ratio, product_click_pay_ucnt_ratio, current_cnt,
                        watch_cnt_show_ratio, avg_watch_duration, use_coupon_pay_amt,
                        coupon_pay_amt_ratio, update_time
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        pay_amt = VALUES(pay_amt),
                        stat_cost = VALUES(stat_cost),
                        gpm = VALUES(gpm),
                        pay_ucnt = VALUES(pay_ucnt),
                        pay_combo_cnt = VALUES(pay_combo_cnt),
                        watch_pay_ucnt_ratio = VALUES(watch_pay_ucnt_ratio),
                        product_click_pay_ucnt_ratio = VALUES(product_click_pay_ucnt_ratio),
                        current_cnt = VALUES(current_cnt),
                        watch_cnt_show_ratio = VALUES(watch_cnt_show_ratio),
                        avg_watch_duration = VALUES(avg_watch_duration),
                        use_coupon_pay_amt = VALUES(use_coupon_pay_amt),
                        coupon_pay_amt_ratio = VALUES(coupon_pay_amt_ratio),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('pay_amt'),
                        item.get('stat_cost'),
                        item.get('gpm'),
                        item.get('pay_ucnt'),
                        item.get('pay_combo_cnt'),
                        item.get('watch_pay_ucnt_ratio'),
                        item.get('product_click_pay_ucnt_ratio'),
                        item.get('current_cnt'),
                        item.get('watch_cnt_show_ratio'),
                        item.get('avg_watch_duration'),
                        item.get('use_coupon_pay_amt'),
                        item.get('coupon_pay_amt_ratio'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入core_data失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_flow_distribution(self, data: List[Dict]) -> int:
        """
        插入流量分布数据

        Args:
            data: 流量分布数据列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    sql = """
                    INSERT INTO flow_distribution
                    (room_id, channel_name, channel_type, pay_amt, pay_ratio, gpm, watch_ratio, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        pay_amt = VALUES(pay_amt),
                        pay_ratio = VALUES(pay_ratio),
                        gpm = VALUES(gpm),
                        watch_ratio = VALUES(watch_ratio),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('channel_name', ''),
                        item.get('channel_type', ''),
                        item.get('pay_amt'),
                        item.get('pay_ratio'),
                        item.get('gpm'),
                        item.get('watch_ratio'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入flow_distribution失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_anchor_lidar(self, data: List[Dict]) -> int:
        """
        插入主播画像数据

        Args:
            data: 主播画像数据列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    sql = """
                    INSERT INTO anchor_lidar
                    (room_id, anchor_id, anchor_name, anchor_img, pay_amt, avg_pay_amt, avg_online_cnt,
                     max_online_cnt, duration, retention_ratio, new_fans_ratio, exposure_view_ratio,
                     exposure_click_ratio, view_interaction_ratio, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        anchor_name = VALUES(anchor_name),
                        anchor_img = VALUES(anchor_img),
                        pay_amt = VALUES(pay_amt),
                        avg_pay_amt = VALUES(avg_pay_amt),
                        avg_online_cnt = VALUES(avg_online_cnt),
                        max_online_cnt = VALUES(max_online_cnt),
                        duration = VALUES(duration),
                        retention_ratio = VALUES(retention_ratio),
                        new_fans_ratio = VALUES(new_fans_ratio),
                        exposure_view_ratio = VALUES(exposure_view_ratio),
                        exposure_click_ratio = VALUES(exposure_click_ratio),
                        view_interaction_ratio = VALUES(view_interaction_ratio),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('anchor_id', ''),
                        item.get('anchor_name', ''),
                        item.get('anchor_img', ''),
                        item.get('pay_amt'),
                        item.get('avg_pay_amt'),
                        item.get('avg_online_cnt'),
                        item.get('max_online_cnt'),
                        item.get('duration'),
                        item.get('retention_ratio'),
                        item.get('new_fans_ratio'),
                        item.get('exposure_view_ratio'),
                        item.get('exposure_click_ratio'),
                        item.get('view_interaction_ratio'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入anchor_lidar失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_products(self, data: List[Dict]) -> int:
        """
        插入商品数据

        Args:
            data: 商品数据列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    sql = """
                    INSERT INTO products
                    (room_id, product_id, title, image_uri, market_price, pay_amt, pay_combo_cnt,
                     product_click_ucnt, product_click_pay_ucnt_ratio, stock_cnt, product_link_index, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        title = VALUES(title),
                        image_uri = VALUES(image_uri),
                        market_price = VALUES(market_price),
                        pay_amt = VALUES(pay_amt),
                        pay_combo_cnt = VALUES(pay_combo_cnt),
                        product_click_ucnt = VALUES(product_click_ucnt),
                        product_click_pay_ucnt_ratio = VALUES(product_click_pay_ucnt_ratio),
                        stock_cnt = VALUES(stock_cnt),
                        product_link_index = VALUES(product_link_index),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('product_id', ''),
                        item.get('title', ''),
                        item.get('image_uri', ''),
                        item.get('market_price'),
                        item.get('pay_amt'),
                        item.get('pay_combo_cnt'),
                        item.get('product_click_ucnt'),
                        item.get('product_click_pay_ucnt_ratio'),
                        item.get('stock_cnt'),
                        item.get('product_link_index'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入products失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_portrait_info(self, data: List[Dict]) -> int:
        """
        插入人群画像数据

        Args:
            data: 人群画像数据列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    sql = """
                    INSERT INTO portrait_info
                    (room_id, distribution_type, dimension_name, display_name, user_type, count, value, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        display_name = VALUES(display_name),
                        count = VALUES(count),
                        value = VALUES(value),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('room_id', ''),
                        item.get('distribution_type', ''),
                        item.get('dimension_name', ''),
                        item.get('display_name', ''),
                        item.get('user_type', ''),
                        item.get('count'),
                        item.get('value'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入portrait_info失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def insert_portrait_overview(self, data: List[Dict]) -> int:
        """
        插入首购复购分析数据

        Args:
            data: 首购复购分析数据列表

        Returns:
            插入数量
        """
        if not data:
            return 0

        conn = self.get_connection()
        if not conn:
            return 0

        insert_count = 0
        try:
            with conn.cursor() as cursor:
                for item in data:
                    # 解析日期
                    begin_date = item.get('begin_date', '')
                    end_date = item.get('end_date', '')
                    if begin_date:
                        begin_date = begin_date.split(' ')[0] if ' ' in begin_date else begin_date
                    if end_date:
                        end_date = end_date.split(' ')[0] if ' ' in end_date else end_date

                    sql = """
                    INSERT INTO portrait_overview
                    (date_type, begin_date, end_date, content_type, user_type,
                     pay_amt, pay_amt_ratio, pay_amt_out_ratio, pay_ucnt,
                     avg_pay_user_amt, pay_cnt, repay_ucnt_ratio,
                     new_fans_pay_amt, old_fans_pay_amt, update_time)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        pay_amt = VALUES(pay_amt),
                        pay_amt_ratio = VALUES(pay_amt_ratio),
                        pay_amt_out_ratio = VALUES(pay_amt_out_ratio),
                        pay_ucnt = VALUES(pay_ucnt),
                        avg_pay_user_amt = VALUES(avg_pay_user_amt),
                        pay_cnt = VALUES(pay_cnt),
                        repay_ucnt_ratio = VALUES(repay_ucnt_ratio),
                        new_fans_pay_amt = VALUES(new_fans_pay_amt),
                        old_fans_pay_amt = VALUES(old_fans_pay_amt),
                        update_time = VALUES(update_time)
                    """
                    cursor.execute(sql, (
                        item.get('date_type', ''),
                        begin_date,
                        end_date,
                        item.get('content_type', ''),
                        item.get('user_type', ''),
                        item.get('pay_amt'),
                        item.get('pay_amt_ratio'),
                        item.get('pay_amt_out_ratio'),
                        item.get('pay_ucnt'),
                        item.get('avg_pay_user_amt'),
                        item.get('pay_cnt'),
                        item.get('repay_ucnt_ratio'),
                        item.get('new_fans_pay_amt'),
                        item.get('old_fans_pay_amt'),
                        item.get('update_time', datetime.now())
                    ))
                    insert_count += 1
            conn.commit()
        except Exception as e:
            print(f"插入portrait_overview失败: {e}")
            conn.rollback()
        finally:
            conn.close()

        return insert_count

    def save_all_data(self, parsed_data: Dict) -> Dict[str, int]:
        """
        保存所有解析后的数据

        Args:
            parsed_data: 解析后的数据字典

        Returns:
            各表插入数量
        """
        result = {
            'live_base_info': 0,
            'core_data': 0,
            'flow_distribution': 0,
            'anchor_lidar': 0,
            'products': 0,
            'portrait_info': 0,
            'portrait_overview': 0
        }

        # 插入live_base_info
        if parsed_data.get('live_base_info'):
            result['live_base_info'] = self.insert_live_base_info(parsed_data['live_base_info'])

        # 插入core_data
        if parsed_data.get('core_data'):
            result['core_data'] = self.insert_core_data(parsed_data['core_data'])

        # 插入flow_distribution
        if parsed_data.get('flow_distribution'):
            result['flow_distribution'] = self.insert_flow_distribution(parsed_data['flow_distribution'])

        # 插入anchor_lidar
        if parsed_data.get('anchor_lidar'):
            result['anchor_lidar'] = self.insert_anchor_lidar(parsed_data['anchor_lidar'])

        # 插入products
        if parsed_data.get('product_list'):
            result['products'] = self.insert_products(parsed_data['product_list'])

        # 插入portrait_info
        if parsed_data.get('portrait_info'):
            result['portrait_info'] = self.insert_portrait_info(parsed_data['portrait_info'])

        # 插入portrait_overview（首购复购分析）
        if parsed_data.get('portrait_overview'):
            result['portrait_overview'] = self.insert_portrait_overview(parsed_data['portrait_overview'])

        return result

    def close(self):
        """关闭数据库连接池"""
        if self.pool:
            self.pool.close()
            print("数据库连接池已关闭")


if __name__ == '__main__':
    # 测试代码
    from parser import LiveDataParser

    # 解析数据
    print("开始解析数据...")
    parser = LiveDataParser()
    parsed_data = parser.parse_all()

    print(f"解析完成: {parsed_data.keys()}")

    # 保存数据（需要先配置数据库）
    # db = DatabaseManager()
    # db.init_tables()
    # result = db.save_all_data(parsed_data)
    # print(f"保存结果: {result}")
