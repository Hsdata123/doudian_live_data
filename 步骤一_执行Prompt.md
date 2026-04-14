# 步骤一：数据获取模块 - 执行Prompt

## 模块目标

实现抖音直播数据的自动化获取功能，包括模拟登录、HTTPS请求拦截等核心功能。通过mitmproxy拦截直播大屏页面的HTTPS请求，获取数据接口的请求和响应信息。

## 步骤1.1：实现模拟登录功能

### 任务描述

使用自动化工具模拟浏览器操作，完成抖音平台的登录认证，并维护有效的登录状态。

### 具体要求

1. **技术选型**
   - 使用Selenium或Playwright作为浏览器自动化工具
   - 优先推荐Playwright，因其更稳定且支持自动等待

2. **登录功能实现**
   - 支持用户名密码登录方式
   - 自动处理验证码（若出现）
   - 支持二维码扫码登录备用方案

3. **Cookie和Token管理**
   - 登录成功后自动提取Cookie
   - 提取必要的认证Token
   - 支持将Cookie和Token持久化存储（JSON文件）
   - 程序启动时自动加载已保存的登录状态

4. **Session维持**
   - 检测登录状态是否有效
   - 登录失效时自动重新登录
   - 设置合理的登录有效期判断逻辑

### 输出要求

- 创建`login`目录
- 实现`login_manager.py`文件，包含`LoginManager`类
- 核心方法：`login()`, `is_logged_in()`, `get_cookies()`, `get_tokens()`, `refresh_login()`

---

## 步骤1.2：实现HTTPS请求拦截

### 任务描述

通过中间人代理技术拦截抖音直播大屏的HTTPS请求，获取数据接口的请求和响应信息。

### 具体要求

1. **技术选型**
   - 使用mitmproxy作为代理工具
   - 编写自定义addons脚本处理请求和响应

2. **代理配置**
   - 配置mitmproxy监听端口（建议使用8080）
   - 自动安装mitmproxy证书
   - 配置Chrome/Firefox的代理设置

3. **请求拦截实现**
   - 拦截特定域名的请求
     - 直播间基础信息：https://compass.jinritemai.com/compass_api/shop/live/live_screen/live_base_info?room_id={直播间ID}
     - 直播大屏首页数据：https://compass.jinritemai.com/compass_api/shop/live/live_screen/core_data?room_id={直播间ID}&index_selected=pay_amt （有value字段的为页面配置了的，没有的是没有配置的，建表的时候需要考虑到）
       - 流量分析：https://compass.jinritemai.com/compass_api/content_live/shop/live_screen/flow_distribution?room_id={直播间ID}
    - 主播分析：https://compass.jinritemai.com/compass_api/shop/live/live_screen/anchor_lidar_detail?room_id={直播间ID}
     - 商品分析（链接汇总）：https://compass.jinritemai.com/compass_api/content_live/shop/live_screen/product_list_after_live?index_selected=&data_range=0&room_id={直播间ID}&page_no=1&page_size=20
       - SKU详情：https://compass.jinritemai.com/compass_api/shop/live/live_screen/product_sku_detail?room_id={直播间ID}&product_id={商品ID}&role=shop&page_no=1&page_size=5
     - 人群分析：
         - https://compass.jinritemai.com/compass_api/content_live/shop/live_screen/portrait_info?room_id={直播间ID}&time_type=1
         - 首购和复购分析：https://compass.jinritemai.com/compass_api/shop/mall/transaction_analysis/portrait_overview?date_type=21&content_type=1
   - 识别数据接口的特征（如包含特定路径或参数）
   - 次级请求，如果不能直接发送请求，则需要手动触发（模拟人工点击对应页面）
   
4. **响应解析**
   - 解析响应状态码
   - 提取响应体中的JSON数据
   - 识别目标数据包的特征

5. **数据提取**
   - 根据URL pattern过滤目标请求
   - 提取直播间相关的数据接口
   - 解析JSON响应中的关键字段

### 输出要求

- 创建`proxy`目录
- 实现`mitmproxy_addon.py`文件作为mitmproxy脚本
- 实现`request_interceptor.py`文件处理请求拦截逻辑
- 输出拦截到的数据到日志或临时文件

---

## 配置管理

创建`config`目录和`config.yaml`配置文件：

```yaml
# 代理配置
proxy:
  host: "127.0.0.1"
  port: 8082

# 请求配置
request:
  timeout: 30
  retry_count: 3
  retry_interval: 2
  request_interval: 1.5

# 登录配置
login:
  username: ""
  password: ""
  cookie_file: "cookies.json"
  token_file: "tokens.json"

# 直播间配置
room:
  base_url: "https://live.douyin.com"
```

---

## 代码结构要求

```
doudian_live_data/
├── config/
│   └── config.yaml
├── login/
│   ├── __init__.py
│   └── login_manager.py
└── proxy/
    ├── __init__.py
    ├── mitmproxy_addon.py
    └── request_interceptor.py
```

---

## 验收标准

1. 步骤1.1：能够通过自动化工具完成抖音登录，并成功保存和加载Cookie/Token
2. 步骤1.2：mitmproxy能够正常启动并拦截HTTPS请求，过滤出直播间数据接口，并将数据保存到本地JSON文件
3. 代码规范：添加必要的注释，遵循PEP8规范
4. 错误处理：所有网络操作都有完善的异常捕获和日志记录
