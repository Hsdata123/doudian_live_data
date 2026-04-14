# -*- coding: utf-8 -*-
"""
抖音直播数据获取系统 - 请求拦截器模块

该模块提供请求拦截和数据解析功能，配合mitmproxy使用
"""

import json
import os
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Callable
from datetime import datetime
import yaml


class RequestInterceptor:
    """请求拦截器"""

    def __init__(self, config_path: str = "../config/config.yaml"):
        """
        初始化拦截器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = self._load_config()

        # API端点配置
        self.api_endpoints = self.config.get('api_endpoints', {})

        # 拦截数据存储
        self.captured_data = {}
        self.lock = threading.Lock()

        # 数据保存目录
        self.data_dir = Path(__file__).parent / 'captured_data'
        self.data_dir.mkdir(exist_ok=True)

        # 回调函数
        self.on_data_captured_callbacks: List[Callable] = []

    def _load_config(self) -> Dict:
        """加载配置文件"""
        config_file = Path(__file__).parent / self.config_path
        if not config_file.exists():
            return {}

        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def register_callback(self, callback: Callable):
        """
        注册数据捕获回调函数

        Args:
            callback: 回调函数，签名为 callback(api_type, room_id, data)
        """
        self.on_data_captured_callbacks.append(callback)

    def add_captured_data(self, api_type: str, room_id: str, data: Dict):
        """
        添加捕获的数据

        Args:
            api_type: API类型
            room_id: 直播间ID
            data: 捕获的数据
        """
        with self.lock:
            key = f"{api_type}_{room_id}"
            self.captured_data[key] = {
                'api_type': api_type,
                'room_id': room_id,
                'data': data,
                'timestamp': datetime.now().isoformat()
            }

            # 触发回调
            for callback in self.on_data_captured_callbacks:
                try:
                    callback(api_type, room_id, data)
                except Exception as e:
                    print(f"回调执行失败: {e}")

            # 保存到文件
            self._save_data(key, self.captured_data[key])

    def get_captured_data(self, api_type: str = None, room_id: str = None) -> Dict:
        """
        获取捕获的数据

        Args:
            api_type: API类型过滤（可选）
            room_id: 直播间ID过滤（可选）

        Returns:
            Dict: 捕获的数据
        """
        with self.lock:
            if api_type and room_id:
                key = f"{api_type}_{room_id}"
                return self.captured_data.get(key, {})

            elif api_type:
                # 返回指定API类型的所有数据
                result = {}
                for key, value in self.captured_data.items():
                    if value.get('api_type') == api_type:
                        result[key] = value
                return result

            elif room_id:
                # 返回指定直播间的所有数据
                result = {}
                for key, value in self.captured_data.items():
                    if value.get('room_id') == room_id:
                        result[key] = value
                return result

            else:
                return self.captured_data.copy()

    def get_core_data(self, room_id: str) -> Optional[Dict]:
        """获取直播大屏首页数据"""
        data = self.get_captured_data('core_data', room_id)
        return data.get('data', {})

    def get_flow_distribution(self, room_id: str) -> Optional[Dict]:
        """获取流量分析数据"""
        data = self.get_captured_data('flow_distribution', room_id)
        return data.get('data', {})

    def get_anchor_lidar_detail(self, room_id: str) -> Optional[Dict]:
        """获取主播分析数据"""
        data = self.get_captured_data('anchor_lidar_detail', room_id)
        return data.get('data', {})

    def get_product_list(self, room_id: str) -> Optional[Dict]:
        """获取商品分析数据"""
        data = self.get_captured_data('product_list', room_id)
        return data.get('data', {})

    def get_product_sku_detail(self, room_id: str, product_id: str) -> Optional[Dict]:
        """获取SKU详情数据"""
        data = self.get_captured_data('product_sku_detail', room_id)
        return data.get('data', {})

    def get_portrait_info(self, room_id: str) -> Optional[Dict]:
        """获取人群分析数据"""
        data = self.get_captured_data('portrait_info', room_id)
        return data.get('data', {})

    def _save_data(self, key: str, data: Dict):
        """保存数据到文件"""
        try:
            filename = f"{key}.json"
            filepath = self.data_dir / filename

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"保存数据失败: {e}")

    def load_from_file(self, filepath: str) -> Dict:
        """
        从文件加载数据

        Args:
            filepath: 文件路径

        Returns:
            Dict: 加载的数据
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载文件失败: {e}")
            return {}

    def get_latest_capture(self, room_id: str) -> Dict:
        """
        获取直播间最新的所有数据

        Args:
            room_id: 直播间ID

        Returns:
            Dict: 所有类型的最新数据
        """
        result = {}

        for api_type in self.api_endpoints.keys():
            key = f"{api_type}_{room_id}"
            if key in self.captured_data:
                result[api_type] = self.captured_data[key].get('data', {})

        return result

    def clear_data(self, room_id: str = None):
        """
        清除捕获的数据

        Args:
            room_id: 直播间ID（可选，不指定则清除所有）
        """
        with self.lock:
            if room_id:
                # 清除指定直播间的数据
                keys_to_remove = [k for k in self.captured_data.keys() if room_id in k]
                for key in keys_to_remove:
                    del self.captured_data[key]
            else:
                # 清除所有数据
                self.captured_data.clear()

        print(f"数据已清除{'（直播间: ' + room_id + '）' if room_id else ''}")

    def export_all_data(self, output_dir: str = None):
        """
        导出所有捕获的数据

        Args:
            output_dir: 输出目录（可选，默认使用数据目录）
        """
        output_dir = output_dir or str(self.data_dir)
        os.makedirs(output_dir, exist_ok=True)

        with self.lock:
            for key, value in self.captured_data.items():
                filename = f"{key}_export.json"
                filepath = Path(output_dir) / filename

                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(value, f, ensure_ascii=False, indent=2)

        print(f"数据已导出到: {output_dir}")


def demo_callback(api_type: str, room_id: str, data: Dict):
    """示例回调函数"""
    print(f"[回调] 捕获到数据 - API: {api_type}, 直播间: {room_id}")


def main():
    """测试函数"""
    print("=" * 50)
    print("请求拦截器测试")
    print("=" * 50)

    # 创建拦截器实例
    interceptor = RequestInterceptor()

    # 注册回调
    interceptor.register_callback(demo_callback)

    # 模拟添加数据
    test_data = {
        'total_gmv': 10000,
        'total_orders': 100,
        'viewers': 5000,
    }

    interceptor.add_captured_data('core_data', '123456', test_data)

    # 获取数据
    data = interceptor.get_captured_data('core_data', '123456')
    print(f"获取到的数据: {data}")

    # 获取最新捕获
    latest = interceptor.get_latest_capture('123456')
    print(f"最新捕获: {latest}")


if __name__ == "__main__":
    main()
