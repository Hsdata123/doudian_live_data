# -*- coding: utf-8 -*-
"""
抖音直播数据获取系统 - 数据获取模块

实现直播间数据的自动化获取，包括：
- 直接HTTP请求获取数据
- 重试机制
- 请求间隔控制
- 超时处理
"""

import json
import time
import random
import requests
from pathlib import Path
from typing import Dict, Optional, List
from datetime import datetime
import yaml


class LiveDataFetcher:
    """抖音直播数据获取器"""

    def __init__(self, config_path: str = "../config/config.yaml"):
        """
        初始化数据获取器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = self._load_config()

        # 加载配置
        self.proxy_config = self.config.get('proxy', {})
        self.request_config = self.config.get('request', {})
        self.api_endpoints = self.config.get('api_endpoints', {})

        # 请求配置参数
        self.timeout = self.request_config.get('timeout', 30)
        self.retry_count = self.request_config.get('retry_count', 3)
        self.retry_interval = self.request_config.get('retry_interval', 2)
        self.request_interval = self.request_config.get('request_interval', 1.5)

        # 基础URL
        self.base_url = self.config.get('room', {}).get('compass_url', 'https://compass.jinritemai.com')

        # 会话对象
        self.session = requests.Session()

        # 最后请求时间（用于间隔控制）
        self.last_request_time = 0

        # Cookie和Token
        self.cookies = {}
        self.tokens = {}

        # 代理配置
        self.proxy = None
        if self.proxy_config.get('host'):
            self.proxy = {
                'http': f"http://{self.proxy_config['host']}:{self.proxy_config['port']}",
                'https': f"http://{self.proxy_config['host']}:{self.proxy_config['port']}"
            }

    def _load_config(self) -> Dict:
        """加载配置文件"""
        config_file = Path(__file__).parent / self.config_path
        if not config_file.exists():
            return {}

        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def load_cookies(self, cookie_file: str = None):
        """
        加载Cookie

        Args:
            cookie_file: Cookie文件路径
        """
        if cookie_file is None:
            cookie_file = self.config.get('login', {}).get('cookie_file', '../../login/cookies.json')

        cookie_path = Path(__file__).parent / cookie_file
        if not cookie_path.exists():
            print(f"Cookie文件不存在: {cookie_path}")
            return

        try:
            with open(cookie_path, 'r', encoding='utf-8') as f:
                cookies_list = json.load(f)

            # 转换为requests可用的格式
            for cookie in cookies_list:
                self.cookies[cookie['name']] = cookie['value']

            print(f"已加载 {len(self.cookies)} 个Cookie")

        except Exception as e:
            print(f"加载Cookie失败: {e}")

    def load_tokens(self, token_file: str = None):
        """
        加载Token

        Args:
            token_file: Token文件路径
        """
        if token_file is None:
            token_file = self.config.get('login', {}).get('token_file', '../../login/tokens.json')

        token_path = Path(__file__).parent / token_file
        if not token_path.exists():
            print(f"Token文件不存在: {token_path}")
            return

        try:
            with open(token_path, 'r', encoding='utf-8') as f:
                self.tokens = json.load(f)

            print(f"已加载 {len(self.tokens)} 个Token")

        except Exception as e:
            print(f"加载Token失败: {e}")

    def _wait_for_interval(self):
        """等待请求间隔"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time

        if elapsed < self.request_interval:
            wait_time = self.request_interval - elapsed
            time.sleep(wait_time)

        self.last_request_time = time.time()

    def _build_headers(self, referer: str = None) -> Dict:
        """
        构建请求头

        Args:
            referer: Referer字段

        Returns:
            Dict: 请求头
        """
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Origin': 'https://compass.jinritemai.com',
        }

        if referer:
            headers['Referer'] = referer
        else:
            headers['Referer'] = 'https://compass.jinritemai.com/'

        # 添加Cookie
        if self.cookies:
            cookie_str = '; '.join([f"{k}={v}" for k, v in self.cookies.items()])
            headers['Cookie'] = cookie_str

        # 添加CSRF Token
        if 'csrf_token' in self.tokens:
            headers['X-CSRF-Token'] = self.tokens['csrf_token']

        return headers

    def _build_url(self, api_type: str, room_id: str, **kwargs) -> str:
        """
        构建请求URL

        Args:
            api_type: API类型
            room_id: 直播间ID
            **kwargs: 其他查询参数

        Returns:
            str: 完整的请求URL
        """
        endpoint = self.api_endpoints.get(api_type, '')
        url = f"{self.base_url}{endpoint}"

        # 添加直播间ID
        params = {'room_id': room_id}
        params.update(kwargs)

        # 构建URL
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        return f"{url}?{query_string}"

    def fetch_data(self, api_type: str, room_id: str, **kwargs) -> Dict:
        """
        获取数据

        Args:
            api_type: API类型
            room_id: 直播间ID
            **kwargs: 其他查询参数

        Returns:
            Dict: 获取到的数据
        """
        # 等待间隔
        self._wait_for_interval()

        # 构建URL
        url = self._build_url(api_type, room_id, **kwargs)

        # 构建请求头
        headers = self._build_headers()

        # 重试机制
        last_error = None
        for attempt in range(self.retry_count):
            try:
                print(f"请求 {api_type} 数据 (尝试 {attempt + 1}/{self.retry_count}): room_id={room_id}")

                response = self.session.get(
                    url,
                    headers=headers,
                    cookies=self.cookies,
                    proxies=self.proxy,
                    timeout=self.timeout
                )

                # 检查响应状态
                if response.status_code == 200:
                    # 解析JSON响应
                    data = response.json()

                    # 验证响应数据
                    if self.validate_response(data):
                        print(f"成功获取 {api_type} 数据")
                        return data
                    else:
                        print(f"响应数据验证失败: {data}")
                        last_error = "响应数据验证失败"
                elif response.status_code == 401 or response.status_code == 403:
                    print(f"认证失败 (状态码: {response.status_code})")
                    last_error = "认证失败"
                    # 触发重新登录
                    return {}
                else:
                    print(f"请求失败 (状态码: {response.status_code})")
                    last_error = f"HTTP {response.status_code}"

            except requests.exceptions.Timeout:
                print(f"请求超时 (尝试 {attempt + 1}/{self.retry_count})")
                last_error = "请求超时"
            except requests.exceptions.ConnectionError as e:
                print(f"连接错误 (尝试 {attempt + 1}/{self.retry_count}): {e}")
                last_error = "连接错误"
            except json.JSONDecodeError as e:
                print(f"JSON解析错误: {e}")
                last_error = "JSON解析错误"
            except Exception as e:
                print(f"未知错误 (尝试 {attempt + 1}/{self.retry_count}): {e}")
                last_error = str(e)

            # 重试前等待
            if attempt < self.retry_count - 1:
                wait_time = self.retry_interval * (2 ** attempt)  # 指数退避
                print(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)

        print(f"获取 {api_type} 数据失败: {last_error}")
        return {}

    def validate_response(self, data: Dict) -> bool:
        """
        验证响应数据

        Args:
            data: 响应数据

        Returns:
            bool: 是否有效
        """
        if not data:
            return False

        # 检查是否包含错误信息
        if 'errno' in data and data['errno'] != 0:
            return False

        if 'error' in data:
            return False

        # 检查是否有数据
        if 'data' in data:
            return True

        return True

    # 便捷方法

    def get_core_data(self, room_id: str) -> Dict:
        """获取直播大屏首页数据"""
        return self.fetch_data('core_data', room_id, index_selected='pay_amt')

    def get_flow_distribution(self, room_id: str) -> Dict:
        """获取流量分析数据"""
        return self.fetch_data('flow_distribution', room_id)

    def get_anchor_lidar_detail(self, room_id: str) -> Dict:
        """获取主播分析数据"""
        return self.fetch_data('anchor_lidar_detail', room_id)

    def get_product_list(self, room_id: str, page_no: int = 1, page_size: int = 20) -> Dict:
        """获取商品分析数据"""
        return self.fetch_data('product_list', room_id,
                              index_selected='', data_range=0,
                              page_no=page_no, page_size=page_size)

    def get_product_sku_detail(self, room_id: str, product_id: str, page_no: int = 1, page_size: int = 5) -> Dict:
        """获取SKU详情数据"""
        return self.fetch_data('product_sku_detail', room_id,
                              product_id=product_id, role='shop',
                              page_no=page_no, page_size=page_size)

    def get_portrait_info(self, room_id: str, time_type: int = 1) -> Dict:
        """获取人群分析数据"""
        return self.fetch_data('portrait_info', room_id, time_type=time_type)

    def get_all_live_data(self, room_id: str) -> Dict:
        """
        获取直播间所有数据

        Args:
            room_id: 直播间ID

        Returns:
            Dict: 所有类型的数据
        """
        result = {}

        print(f"开始获取直播间 {room_id} 的所有数据...")

        # 获取各项数据
        data_types = [
            ('core_data', self.get_core_data),
            ('flow_distribution', self.get_flow_distribution),
            ('anchor_lidar_detail', self.get_anchor_lidar_detail),
            ('product_list', self.get_product_list),
            ('portrait_info', self.get_portrait_info),
        ]

        for api_type, fetch_func in data_types:
            try:
                if api_type == 'product_list':
                    data = fetch_func(room_id)
                else:
                    data = fetch_func(room_id)

                result[api_type] = data

                # 每次请求后等待
                time.sleep(self.request_interval)

            except Exception as e:
                print(f"获取 {api_type} 失败: {e}")
                result[api_type] = {}

        print(f"完成获取直播间 {room_id} 的数据，共 {len(result)} 项")
        return result


class RetryableRequest:
    """可重试的请求封装"""

    def __init__(self, fetcher: LiveDataFetcher):
        self.fetcher = fetcher

    def execute(self, func, *args, **kwargs) -> Dict:
        """
        执行请求并重试

        Args:
            func: 请求函数
            *args: 位置参数
            **kwargs: 关键字参数

        Returns:
            Dict: 请求结果
        """
        last_error = None

        for attempt in range(self.fetcher.retry_count):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_error = e
                print(f"请求失败 (尝试 {attempt + 1}/{self.fetcher.retry_count}): {e}")

                if attempt < self.fetcher.retry_count - 1:
                    wait_time = self.fetcher.retry_interval * (2 ** attempt)
                    time.sleep(wait_time)

        print(f"请求最终失败: {last_error}")
        return {}


def main():
    """测试函数"""
    print("=" * 50)
    print("抖音直播数据获取器测试")
    print("=" * 50)

    # 创建数据获取器
    fetcher = LiveDataFetcher()

    # 加载Cookie和Token
    fetcher.load_cookies()
    fetcher.load_tokens()

    # 测试获取数据（需要提供真实的room_id）
    # room_id = "your_room_id"
    # data = fetcher.get_core_data(room_id)
    # print(f"获取到的数据: {data}")

    print("\n提示: 请提供真实的直播间ID进行测试")


if __name__ == "__main__":
    main()
