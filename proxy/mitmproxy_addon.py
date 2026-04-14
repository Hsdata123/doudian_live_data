# -*- coding: utf-8 -*-
"""
抖音直播数据获取系统 - mitmproxy请求拦截脚本

使用方法:
    mitmproxy -s mitmproxy_addon.py --listen-port 8080

或者使用mitmdump:
    mitmdump -s mitmproxy_addon.py --listen-port 8080
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from mitmproxy import http, ctx
from urllib.parse import urlparse, parse_qs


class DouyinLiveInterceptor:
    """抖音直播数据拦截器"""

    # 目标域名
    TARGET_HOSTS = [
        'compass.jinritemai.com',
        'live.douyin.com',
    ]

    # 目标接口路径
    TARGET_PATHS = [
        '/compass_api/shop/live/live_screen/live_base_info',
        '/compass_api/shop/live/live_screen/core_data',
        '/compass_api/content_live/shop/live_screen/flow_distribution',
        '/compass_api/shop/live/live_screen/anchor_lidar_detail',
        '/compass_api/content_live/shop/live_screen/product_list_after_live',
        '/compass_api/shop/live/live_screen/product_sku_detail',
        '/compass_api/content_live/shop/live_screen/portrait_info',
        '/compass_api/shop/mall/transaction_analysis/portrait_overview',
    ]

    # 数据存储
    captured_data = {}
    request_count = 0

    def __init__(self):
        """初始化拦截器"""
        # 创建数据保存目录
        self.data_dir = Path(__file__).parent / 'captured_data'
        try:
            self.data_dir.mkdir(exist_ok=True)
            ctx.log.info(f"数据保存目录创建成功: {self.data_dir}")
        except Exception as e:
            ctx.log.error(f"创建数据保存目录失败: {e}")

        # 日志文件
        self.log_file = self.data_dir / 'intercept_log.txt'

        ctx.log.info("=" * 50)
        ctx.log.info("抖音直播数据拦截器已启动")
        ctx.log.info(f"数据保存目录: {self.data_dir}")
        ctx.log.info(f"日志文件: {self.log_file}")
        ctx.log.info("=" * 50)

    def _is_target_request(self, flow: http.HTTPFlow) -> bool:
        """判断是否为目标请求"""
        # 检查域名
        host = flow.request.pretty_host
        if not any(target_host in host for target_host in self.TARGET_HOSTS):
            return False

        # 检查路径
        path = flow.request.path

        # # 严格匹配 portrait_overview，只匹配不存在trend 且 content_type=1 且 date_type=21 或 999
        # if 'portrait_overview' in path:
        #     url = flow.request.pretty_url
        #     if 'content_type=1' in url and 'trend' not in url and ('date_type=21' in url or 'date_type=999' in url):
        #         return True
        #     return False

        return any(target_path in path for target_path in self.TARGET_PATHS)

    def _extract_room_id(self, url: str) -> str:
        """从URL中提取直播间ID"""
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        room_ids = query_params.get('room_id', [])
        return room_ids[0] if room_ids else 'unknown'

    def _extract_product_id(self, url: str) -> str:
        """从URL中提取商品ID"""
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        product_ids = query_params.get('product_id', [])
        return product_ids[0] if product_ids else 'unknown'

    def _get_api_type(self, path: str) -> str:
        """根据路径判断API类型"""
        if 'live_base_info' in path:
            return 'live_base_info'
        elif 'core_data' in path:
            return 'core_data'
        elif 'flow_distribution' in path:
            return 'flow_distribution'
        elif 'anchor_lidar_detail' in path:
            return 'anchor_lidar_detail'
        elif 'product_list' in path:
            return 'product_list'
        elif 'product_sku_detail' in path:
            return 'product_sku_detail'
        elif 'portrait_info' in path:
            return 'portrait_info'
        elif 'portrait_overview' in path:
            return 'portrait_overview'
        return 'unknown'

    def request(self, flow: http.HTTPFlow):
        """处理请求"""
        if not self._is_target_request(flow):
            return

        self.request_count += 1

        # 提取关键信息
        url = flow.request.pretty_url
        path = flow.request.path
        method = flow.request.method
        room_id = self._extract_room_id(url)
        api_type = self._get_api_type(path)

        # 获取请求头
        headers = dict(flow.request.headers)

        # 获取请求体
        request_body = None
        if flow.request.content:
            try:
                request_body = flow.request.content.decode('utf-8')
            except:
                request_body = str(flow.request.content)

        # 记录日志
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_msg = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {method} {api_type} - room_id: {room_id}"
        ctx.log.info(log_msg)
        self._write_log(log_msg)

        # 存储请求信息（使用时间戳确保唯一性）
        key = f"{api_type}_{room_id}_{timestamp}"
        if key not in self.captured_data:
            self.captured_data[key] = {}

        self.captured_data[key]['request'] = {
            'url': url,
            'method': method,
            'headers': headers,
            'body': request_body,
            'timestamp': datetime.now().isoformat(),
        }

    def response(self, flow: http.HTTPFlow):
        """处理响应"""
        if not self._is_target_request(flow):
            return

        # 提取关键信息
        url = flow.request.pretty_url
        path = flow.request.path
        room_id = self._extract_room_id(url)
        api_type = self._get_api_type(path)

        # 获取响应状态码
        status_code = flow.response.status_code

        # 获取响应头
        headers = dict(flow.response.headers)

        # 获取响应体
        response_body = None
        if flow.response.content:
            try:
                # 尝试解析JSON
                response_body = flow.response.content.decode('utf-8')
                try:
                    json_data = json.loads(response_body)
                    response_body = json_data
                except:
                    pass
            except:
                response_body = str(flow.response.content)

        # 记录响应状态
        log_msg = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] RESPONSE {api_type} - room_id: {room_id} - status: {status_code}"
        ctx.log.info(log_msg)
        self._write_log(log_msg)

        # 存储响应信息（直接保存，不使用缓存，避免覆盖问题）
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        key = f"{api_type}_{room_id}_{timestamp}"

        # 对于 portrait_overview，只保存响应体小于10KB的数据
        if 'portrait_overview' in api_type and flow.response.content:
            content_size = len(flow.response.content)
            if content_size > 10 * 1024:
                ctx.log.info(f"跳过 portrait_overview 大文件: {content_size} bytes")
                return

        # 构建完整数据并保存
        data = {
            'request': {
                'url': url,
                'method': 'GET',
                'headers': {},
                'body': None,
                'timestamp': datetime.now().isoformat(),
            },
            'response': {
                'status_code': status_code,
                'headers': headers,
                'body': response_body,
                'timestamp': datetime.now().isoformat(),
            }
        }

        # 保存到文件
        self._save_to_file(key, data)

    def _write_log(self, message: str):
        """写入日志文件"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(message + '\n')
        except Exception as e:
            ctx.log.error(f"写入日志失败: {e}")

    def _save_to_file(self, key: str, data: dict):
        """保存数据到文件"""
        try:
            filename = f"{key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = self.data_dir / filename
            ctx.log.info(f"准备保存数据到: {filepath}")

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            ctx.log.info(f"数据已保存到: {filepath}")

        except Exception as e:
            ctx.log.error(f"保存数据失败: {e}")
            import traceback
            ctx.log.error(f"详细错误: {traceback.format_exc()}")

    def done(self):
        """拦截器完成时调用"""
        ctx.log.info("=" * 50)
        ctx.log.info(f"拦截器已停止，共拦截 {self.request_count} 个请求")
        ctx.log.info("=" * 50)


# 注册拦截器
addons = [
    DouyinLiveInterceptor()
]
