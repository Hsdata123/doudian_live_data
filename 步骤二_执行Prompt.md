# 步骤二：数据解析与存储模块 - 执行Prompt

## 模块目标

解析步骤一拦截获取的JSON数据，并存储到MySQL数据库中。

---

## 步骤2.1：实现JSON数据解析

### 任务描述

解析mitmproxy拦截获取的JSON响应数据，提取关键业务指标。

### 具体要求

1. **解析目标数据**
   - live_base_info：直播间基础信息（主播昵称、直播状态、开播时间等）
   - core_data：直播大屏核心指标（GMV、订单数、转化率等）
   - flow_distribution：流量分析（流量来源分布）
   - anchor_lidar_detail：主播分析（主播画像数据）
   - product_list：商品分析（商品列表）
   - portrait_info：人群分析（用户画像）

2. **字段提取**
   - 使用jsonpath或直接字典访问提取数据
   - 处理可能为空的值（没有value字段的指标）
   - 统一数据格式（金额单位转换、时间格式转换等）

3. **数据规范化**
   - 直播间ID提取
   - 时间戳处理
   - 数值单位统一（如：分转元、秒转分钟等）
   - 数据需要判断是否重复

### 输出要求

- 创建`parser`目录
- 实现`data_parser.py`文件，包含`LiveDataParser`类
- 核心方法：`parse_live_base_info()`, `parse_core_data()`, `parse_flow_distribution()`, `parse_anchor_lidar()`, `parse_product_list()`, `parse_portrait_info()`

---

## 步骤2.2：实现数据库写入

### 任务描述

设计合理的数据库表结构，将解析后的数据写入MySQL数据库。

### 具体要求

1. **数据库表设计**
   - 直播间基础信息表
   - 核心数据指标表（core_data）
   - 流量分布表（flow_distribution）
   - 主播画像表（anchor_lidar_detail）
   - 商品数据表（product_list）
   - 人群画像表（portrait_info）

2. **增量更新逻辑**
   - 根据直播间ID和时间戳判断是否已存在
   - 已存在则更新，不存在则插入
   - 记录数据更新时间

3. **数据库配置**
   - 支持从config.yaml读取数据库连接信息
   - 使用SQLAlchemy或pymysql操作数据库
   - 支持连接池和重连机制

### 输出要求

- 实现`database.py`文件，包含`DatabaseManager`类
- 核心方法：`init_tables()`, `insert_core_data()`, `insert_flow_distribution()`, `insert_anchor_lidar()`, `insert_product_list()`, `insert_portrait_info()`, `upsert_data()`

---

## 数据结构设计

### 1. 直播间基础信息表 (live_base_info)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| room_id | VARCHAR(64) | 直播间ID（主键） |
| live_status | INT | 直播状态 |
| nickname | VARCHAR(128) | 主播昵称 |
| avatar_uri | VARCHAR(512) | 头像URL |
| app_platform | VARCHAR(32) | APP平台 |
| is_ecom_room | TINYINT(1) | 是否电商直播间 |
| is_self | TINYINT(1) | 是否本人 |
| live_start_time | DATETIME | 直播开始时间 |
| live_end_time | DATETIME | 直播结束时间 |
| live_start_ts | BIGINT | 直播开始时间戳 |
| live_end_ts | BIGINT | 直播结束时间戳 |
| server_cur_time | DATETIME | 服务器当前时间 |
| account_bind | TINYINT(1) | 是否绑定账号 |
| create_time | DATETIME | 创建时间 |
| update_time | DATETIME | 更新时间 |

### 2. 核心数据指标表 (core_data)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT | 自增主键 |
| room_id | VARCHAR(64) | 直播间ID |
| index_name | VARCHAR(64) | 指标名称 |
| index_display | VARCHAR(128) | 指标显示名称 |
| value | DECIMAL(20,4) | 指标值 |
| unit | VARCHAR(16) | 单位 |
| data_time | DATETIME | 数据时间 |
| update_time | DATETIME | 更新时间 |

**注意**：有value字段的为页面配置了的指标，没有value字段的是没有配置的，建表时需要考虑到。

### 3. 流量分布表 (flow_distribution)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT | 自增主键 |
| room_id | VARCHAR(64) | 直播间ID |
| source_type | VARCHAR(32) | 流量来源类型 |
| source_name | VARCHAR(64) | 流量来源名称 |
| uv | INT | 访客数 |
| uv_ratio | DECIMAL(10,4) | 占比 |
| data_time | DATETIME | 数据时间 |
| update_time | DATETIME | 更新时间 |

### 4. 主播画像表 (anchor_lidar)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT | 自增主键 |
| room_id | VARCHAR(64) | 直播间ID |
| gender | VARCHAR(16) | 性别 |
| age_range | VARCHAR(32) | 年龄段 |
| province | VARCHAR(32) | 省份 |
| city | VARCHAR(32) | 城市 |
| interest | TEXT | 兴趣标签 |
| data_time | DATETIME | 数据时间 |
| update_time | DATETIME | 更新时间 |

### 5. 商品数据表 (products)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT | 自增主键 |
| room_id | VARCHAR(64) | 直播间ID |
| product_id | VARCHAR(64) | 商品ID |
| product_name | VARCHAR(256) | 商品名称 |
| price | DECIMAL(10,2) | 价格 |
| sales | INT | 销量 |
| gmv | DECIMAL(20,2) | GMV |
| clicks | INT | 点击数 |
| cart_cnt | INT | 加购数 |
| data_time | DATETIME | 数据时间 |
| update_time | DATETIME | 更新时间 |

### 6. 人群画像表 (portrait_info)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | BIGINT | 自增主键 |
| room_id | VARCHAR(64) | 直播间ID |
| gender | VARCHAR(16) | 性别 |
| age_range | VARCHAR(32) | 年龄段 |
| province | VARCHAR(32) | 省份 |
| city | VARCHAR(32) | 城市 |
| consumption_level | VARCHAR(32) | 消费等级 |
| data_time | DATETIME | 数据时间 |
| update_time | DATETIME | 更新时间 |

注意：表设计只是部分字段，需要根据解析的json文件来具体设计。

---

## 代码结构要求

```
doudian_live_data/
├── config/
│   └── config.yaml
├── login/
│   ├── __init__.py
│   └── login_manager.py
├── proxy/
│   ├── __init__.py
│   ├── mitmproxy_addon.py
│   ├── request_interceptor.py
│   └── captured_data/          # 拦截的JSON数据
├── parser/
│   ├── __init__.py
│   └── data_parser.py
└── database/
    ├── __init__.py
    └── database.py
```

---

## 配置管理

在`config/config.yaml`中更新数据库配置：

```yaml
# 数据库配置
database:
  host: "localhost"
  port: 3306
  database: "doudian_live"
  username: "root"
  password: ""
  charset: "utf8mb4"

# 数据解析配置
parser:
  data_dir: "./proxy/captured_data"
  output_dir: "./output"
```

---

## 验收标准

1. 步骤2.1：能够正确解析JSON数据，提取所有关键指标
2. 步骤2.2：数据库表创建成功，能够执行增删改查操作
3. 数据写入：能够将解析后的数据成功写入数据库
4. 增量更新：已存在的数据能够正确更新
5. 代码规范：添加必要的注释，遵循PEP8规范
6. 错误处理：所有数据库操作都有完善的异常捕获和日志记录
