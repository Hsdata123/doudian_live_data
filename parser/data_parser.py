# -*- coding: utf-8 -*-
"""
抖音直播数据解析模块

解析mitmproxy拦截获取的JSON响应数据，提取关键业务指标。
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


class LiveDataParser:
    """抖音直播数据解析器"""

    def __init__(self, data_dir: str = None):
        """
        初始化解析器

        Args:
            data_dir: JSON数据文件目录
        """
        # 获取项目根目录
        if data_dir is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(project_root, "proxy", "captured_data")
        self.data_dir = Path(data_dir)
        self.raw_data = {}

    def load_json_file(self, filepath: Path) -> Optional[Dict]:
        """
        加载JSON文件

        Args:
            filepath: JSON文件路径

        Returns:
            解析后的JSON数据，失败返回None
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载JSON文件失败 {filepath}: {e}")
            return None

    def get_all_files(self) -> List[Path]:
        """
        获取数据目录下的所有JSON文件

        Returns:
            JSON文件列表
        """
        if not self.data_dir.exists():
            print(f"数据目录不存在: {self.data_dir}")
            return []

        json_files = list(self.data_dir.glob("*.json"))
        # 排除日志文件
        json_files = [f for f in json_files if 'intercept_log' not in f.name]
        return json_files

    def load_all_data(self) -> Dict[str, Dict]:
        """
        加载目录下所有JSON文件

        Returns:
            分类后的数据字典
        """
        files = self.get_all_files()
        self.raw_data = {
            'live_base_info': [],
            'core_data': [],
            'flow_distribution': [],
            'anchor_lidar_detail': [],
            'product_list': [],
            'portrait_info': [],
            'portrait_overview': []
        }

        for filepath in files:
            data = self.load_json_file(filepath)
            if data is None:
                continue

            # 根据文件名分类
            if 'live_base_info' in filepath.name:
                self.raw_data['live_base_info'].append(data)
            elif 'core_data' in filepath.name:
                self.raw_data['core_data'].append(data)
            elif 'flow_distribution' in filepath.name:
                self.raw_data['flow_distribution'].append(data)
            elif 'anchor_lidar_detail' in filepath.name:
                self.raw_data['anchor_lidar_detail'].append(data)
            elif 'product_list' in filepath.name:
                self.raw_data['product_list'].append(data)
            elif 'portrait_info' in filepath.name:
                self.raw_data['portrait_info'].append(data)
            elif 'portrait_overview' in filepath.name:
                self.raw_data['portrait_overview'].append(data)

        return self.raw_data

    def _get_value(self, item: Dict, key: str, default: Any = None) -> Any:
        """
        从字典中获取值，处理可能为空的情况

        Args:
            item: 数据字典
            key: 键名
            default: 默认值

        Returns:
            值或默认值
        """
        if key not in item:
            return default

        value_obj = item.get(key)
        if value_obj is None:
            return default

        # 如果是字典，尝试获取value字段
        if isinstance(value_obj, dict):
            return value_obj.get('value', default)

        return value_obj

    def _get_unit(self, item: Dict, key: str, default: str = None) -> str:
        """
        获取值的单位

        Args:
            item: 数据字典
            key: 键名
            default: 默认单位

        Returns:
            单位字符串
        """
        if key not in item:
            return default

        value_obj = item.get(key)
        if value_obj is None:
            return default

        if isinstance(value_obj, dict):
            return value_obj.get('unit', default)

        return default

    def parse_live_base_info(self, data: Dict) -> Dict:
        """
        解析直播间基础信息（live_base_info）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的直播间基础信息
        """
        result = {}

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})

            result = {
                'room_id': room_id,
                'live_status': data_info.get('live_status', ''),
                'nickname': data_info.get('nickname', ''),
                'avatar_uri': data_info.get('avatar_uri', ''),
                'app_platform': data_info.get('app_platform', ''),
                'is_ecom_room': data_info.get('is_ecom_room', False),
                'is_self': data_info.get('is_self', False),
                'live_start_time': data_info.get('live_start_time', ''),
                'live_end_time': data_info.get('live_end_time', ''),
                'live_start_ts': data_info.get('live_start_ts', 0),
                'live_end_ts': data_info.get('live_end_ts', 0),
                'server_cur_time': data_info.get('server_cur_time', ''),
                'account_bind': data_info.get('account_bind', False),
                'update_time': datetime.now()
            }

        except Exception as e:
            print(f"解析live_base_info失败: {e}")

        return result

    def parse_core_data(self, data: Dict) -> Dict:
        """
        解析核心数据（core_data）- 宽表格式

        Args:
            data: 原始JSON数据

        Returns:
            解析后的核心数据（宽表格式）
        """
        result = {}

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})
            core_data_list = data_info.get('core_data', [])

            # 构建宽表格式
            result['room_id'] = room_id

            for item in core_data_list:
                index_name = item.get('index_name', '')
                # 处理有value字段和没有value字段的情况
                if 'value' in item:
                    value = self._get_value(item, 'value')
                else:
                    value = None

                # 将index_name作为字段名
                if index_name:
                    result[index_name] = value

            result['update_time'] = datetime.now()

        except Exception as e:
            print(f"解析core_data失败: {e}")

        return result

    def parse_flow_distribution(self, data: Dict) -> List[Dict]:
        """
        解析流量分布数据（flow_distribution）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的流量分布列表
        """
        result = []

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})

            # 解析自然流量
            natural_data = data_info.get('natural_data', [])
            for item in natural_data:
                parsed_item = {
                    'room_id': room_id,
                    'channel_name': item.get('channel_name', ''),
                    'channel_type': 'natural',
                    'pay_amt': self._get_value(item, 'pay_amt'),
                    'pay_ratio': self._get_value(item, 'pay_ratio'),
                    'gpm': self._get_value(item, 'gpm'),
                    'watch_ratio': self._get_value(item, 'watch_ratio'),
                    'update_time': datetime.now()
                }
                result.append(parsed_item)

            # 解析付费流量
            ad_data = data_info.get('ad_data', [])
            for item in ad_data:
                parsed_item = {
                    'room_id': room_id,
                    'channel_name': item.get('channel_name', ''),
                    'channel_type': 'ad',
                    'pay_amt': self._get_value(item, 'pay_amt'),
                    'pay_ratio': self._get_value(item, 'pay_ratio'),
                    'gpm': self._get_value(item, 'gpm'),
                    'watch_ratio': self._get_value(item, 'watch_ratio'),
                    'update_time': datetime.now()
                }
                result.append(parsed_item)

        except Exception as e:
            print(f"解析flow_distribution失败: {e}")

        return result

    def parse_anchor_lidar(self, data: Dict) -> List[Dict]:
        """
        解析主播画像数据（anchor_lidar_detail）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的主播画像数据列表
        """
        result = []

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})
            info_list = data_info.get('info_list', [])

            for item in info_list:
                parsed_item = {
                    'room_id': room_id,
                    'anchor_id': item.get('anchor_id', ''),
                    'anchor_name': item.get('name', ''),
                    'anchor_img': item.get('img', ''),
                    'pay_amt': self._get_value(item, 'pay_amt'),
                    'avg_pay_amt': self._get_value(item, 'avg_pay_amt'),
                    'avg_online_cnt': self._get_value(item, 'avg_online_cnt'),
                    'max_online_cnt': self._get_value(item, 'max_online_cnt'),
                    'duration': item.get('duration'),
                    'retention_ratio': item.get('retention_ratio'),
                    'new_fans_ratio': item.get('new_fans_ratio'),
                    'exposure_view_ratio': item.get('exposure_view_ratio'),
                    'exposure_click_ratio': item.get('exposure_click_ratio'),
                    'view_interaction_ratio': item.get('view_interaction_ratio'),
                    'update_time': datetime.now()
                }
                result.append(parsed_item)

        except Exception as e:
            print(f"解析anchor_lidar_detail失败: {e}")

        return result

    def parse_product_list(self, data: Dict) -> List[Dict]:
        """
        解析商品列表数据（product_list）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的商品列表
        """
        result = []

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})
            # 数据在 data_result 而不是 product_info_list
            product_list = data_info.get('data_result', [])

            for idx, item in enumerate(product_list):
                parsed_item = {
                    'room_id': room_id,
                    'product_id': item.get('product_id', ''),
                    'title': item.get('title', ''),
                    'image_uri': item.get('image_uri', ''),
                    'market_price': self._get_value(item, 'market_price'),
                    'pay_amt': self._get_value(item, 'pay_amt'),
                    'pay_combo_cnt': self._get_value(item, 'pay_combo_cnt'),
                    'product_click_ucnt': self._get_value(item, 'product_click_ucnt'),
                    'product_click_pay_ucnt_ratio': self._get_value(item, 'product_click_pay_ucnt_ratio'),
                    'stock_cnt': self._get_value(item, 'stock_cnt'),
                    'product_link_index': idx + 1,  # 原始顺序索引，从1开始
                    'update_time': datetime.now()
                }
                result.append(parsed_item)

        except Exception as e:
            print(f"解析product_list失败: {e}")

        return result

    def parse_portrait_info(self, data: Dict) -> List[Dict]:
        """
        解析人群画像数据（portrait_info）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的人群画像数据列表
        """
        result = []

        try:
            # 从request中获取room_id
            request_info = data.get('request', {})
            url = request_info.get('url', '')
            room_id = self._extract_room_id(url)

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            data_info = body.get('data', {})

            # 解析人群分布
            crowd_distribution = data_info.get('crowd_distribution', [])

            for dist in crowd_distribution:
                dist_type = dist.get('distribution_type', '')
                bar_graph = dist.get('bar_graph', [])

                # 将每个维度展开为单独的行
                for item in bar_graph:
                    parsed_item = {
                        'room_id': room_id,
                        'distribution_type': dist_type,
                        'dimension_name': item.get('dimension_name', ''),
                        'display_name': item.get('display_name', ''),
                        'user_type': item.get('user_type', ''),
                        'count': item.get('count'),
                        'value': item.get('value'),
                        'update_time': datetime.now()
                    }
                    result.append(parsed_item)

        except Exception as e:
            print(f"解析portrait_info失败: {e}")

        return result

    def parse_portrait_overview(self, data: Dict) -> List[Dict]:
        """
        解析首购和复购分析数据（portrait_overview）

        Args:
            data: 原始JSON数据

        Returns:
            解析后的首购复购数据列表
        """
        result = []

        try:
            # 从request中获取URL参数
            request_info = data.get('request', {})
            url = request_info.get('url', '')

            # 解析URL参数
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)

            # 获取日期参数
            date_type = query_params.get('date_type', [''])[0]
            begin_date = query_params.get('begin_date', [''])[0]
            end_date = query_params.get('end_date', [''])[0]
            content_type = query_params.get('content_type', [''])[0]

            # 从response中获取数据
            response_info = data.get('response', {})
            body = response_info.get('body', {})

            if not body or 'data' not in body:
                return result

            # portrait_overview的data是列表，不是字典
            data_list = body.get('data', [])
            attributes = body.get('attributes', [])

            # 跳过趋势数据（只有1条数据且没有attributes的情况）
            if not attributes:
                return result

            # 构建指标名称映射
            index_map = {}
            for attr in attributes:
                index_name = attr.get('index_name', '')
                index_display = attr.get('index_display', '')
                index_map[index_name] = index_display

            # 解析每条数据（首购/复购用户）
            for idx, item in enumerate(data_list):
                metrics = item.get('metrics', {})
                parsed_item = {
                    'date_type': date_type,
                    'begin_date': begin_date,
                    'end_date': end_date,
                    'content_type': content_type,
                    'user_type': 'first_purchase' if idx == 0 else 'repeat_purchase',
                    'update_time': datetime.now()
                }

                # 解析各个指标
                for index_name, index_display in index_map.items():
                    if index_name in metrics:
                        metric_data = metrics[index_name]
                        # 获取value值
                        if 'value' in metric_data:
                            value_data = metric_data.get('value', {})
                            parsed_item[index_name] = value_data.get('value')
                            parsed_item[f'{index_name}_unit'] = value_data.get('unit')
                        # 获取value_ratio（占比）
                        if 'value_ratio' in metric_data:
                            ratio_data = metric_data.get('value_ratio', {})
                            parsed_item[f'{index_name}_ratio'] = ratio_data.get('value')
                        # 获取out_period_ratio（同期比）
                        if 'out_period_ratio' in metric_data:
                            out_ratio_data = metric_data.get('out_period_ratio', {})
                            parsed_item[f'{index_name}_out_ratio'] = out_ratio_data.get('value')

                result.append(parsed_item)

        except Exception as e:
            print(f"解析portrait_overview失败: {e}")

        return result

    def _extract_room_id(self, url: str) -> str:
        """
        从URL中提取直播间ID

        Args:
            url: 请求URL

        Returns:
            直播间ID
        """
        from urllib.parse import urlparse, parse_qs

        try:
            parsed = urlparse(url)
            query_params = parse_qs(parsed.query)
            room_ids = query_params.get('room_id', [])
            return room_ids[0] if room_ids else ''
        except:
            return ''

    def parse_all(self) -> Dict[str, Any]:
        """
        解析所有数据

        Returns:
            所有解析后的数据
        """
        # 加载所有原始数据
        self.load_all_data()

        parsed_data = {
            'live_base_info': [],
            'core_data': [],
            'flow_distribution': [],
            'anchor_lidar': [],
            'product_list': [],
            'portrait_info': [],
            'portrait_overview': []
        }

        # 解析live_base_info
        for data in self.raw_data.get('live_base_info', []):
            parsed = self.parse_live_base_info(data)
            if parsed:
                parsed_data['live_base_info'].append(parsed)

        # 解析core_data（宽表格式，每条数据是一个字典）
        for data in self.raw_data.get('core_data', []):
            parsed = self.parse_core_data(data)
            if parsed:
                parsed_data['core_data'].append(parsed)

        # 解析flow_distribution
        for data in self.raw_data.get('flow_distribution', []):
            parsed = self.parse_flow_distribution(data)
            parsed_data['flow_distribution'].extend(parsed)

        # 解析anchor_lidar
        for data in self.raw_data.get('anchor_lidar_detail', []):
            parsed = self.parse_anchor_lidar(data)
            if parsed:
                parsed_data['anchor_lidar'].extend(parsed)

        # 解析product_list
        for data in self.raw_data.get('product_list', []):
            parsed = self.parse_product_list(data)
            parsed_data['product_list'].extend(parsed)

        # 按入库顺序，同 room_id 分组，序号递增
        if parsed_data['product_list']:
            from collections import defaultdict
            room_index = defaultdict(int)
            seen_products = {}  # (room_id, product_id) -> item

            for item in parsed_data['product_list']:
                room_id = item['room_id']
                product_id = item['product_id']
                key = (room_id, product_id)

                if key in seen_products:
                    # 已存在，跳过（去重）
                    continue

                # 递增序号
                room_index[room_id] += 1
                item['product_link_index'] = room_index[room_id]
                seen_products[key] = item

            parsed_data['product_list'] = list(seen_products.values())

        # 解析portrait_info
        for data in self.raw_data.get('portrait_info', []):
            parsed = self.parse_portrait_info(data)
            if parsed:
                parsed_data['portrait_info'].extend(parsed)

        # 解析portrait_overview（首购和复购分析）
        for data in self.raw_data.get('portrait_overview', []):
            parsed = self.parse_portrait_overview(data)
            if parsed:
                parsed_data['portrait_overview'].extend(parsed)

        return parsed_data


if __name__ == '__main__':
    # 测试代码
    parser = LiveDataParser()
    result = parser.parse_all()

    print("=" * 50)
    print(f"core_data: {len(result['core_data'])} 条")
    print(f"flow_distribution: {len(result['flow_distribution'])} 条")
    print(f"anchor_lidar: {len(result['anchor_lidar'])} 条")
    print(f"product_list: {len(result['product_list'])} 条")
    print(f"portrait_info: {len(result['portrait_info'])} 条")
    print(f"portrait_overview: {len(result['portrait_overview'])} 条")
    print("=" * 50)

    # 打印portrait_overview示例
    if result['portrait_overview']:
        print("\nportrait_overview示例:")
        for item in result['portrait_overview']:
            print(item)
            break

    # 打印一条core_data示例
    if result['core_data']:
        print("\ncore_data示例:")
        print(result['core_data'][0])
