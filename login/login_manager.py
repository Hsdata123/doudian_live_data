# -*- coding: utf-8 -*-
"""
抖音直播数据获取系统 - 登录管理模块

使用Playwright实现抖音平台的自动化登录功能，支持：
- 用户名密码登录
- 二维码扫码登录
- Cookie和Token持久化存储
- 自动检测登录状态
"""

import json
import os
import time
from pathlib import Path
from typing import Optional, Dict, List
import yaml


class LoginManager:
    """抖音登录管理器"""

    def __init__(self, config_path: str = "../config/config.yaml"):
        """
        初始化登录管理器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = self._load_config()

        # 从配置中获取参数
        self.login_config = self.config.get('login', {})
        self.username = self.login_config.get('username', '')
        self.password = self.login_config.get('password', '')
        self.cookie_file = self.login_config.get('cookie_file', 'cookies.json')
        self.token_file = self.login_config.get('token_file', 'tokens.json')

        # Playwright实例（延迟初始化）
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

        # 登录状态
        self._is_logged_in = False

    def _load_config(self) -> Dict:
        """加载配置文件"""
        config_file = Path(__file__).parent / self.config_path
        if not config_file.exists():
            # 返回默认配置
            return {
                'login': {
                    'username': '',
                    'password': '',
                    'cookie_file': 'cookies.json',
                    'token_file': 'tokens.json'
                }
            }

        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _get_browser(self):
        """获取或启动浏览器"""
        if self.browser is None:
            from playwright.sync_api import sync_playwright
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=False,  # 需要手动扫码或输入验证码
                args=['--disable-blink-features=AutomationControlled']
            )
        return self.browser

    def _get_context(self):
        """获取浏览器上下文"""
        if self.context is None:
            browser = self._get_browser()
            self.context = browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
        return self.context

    def _get_page(self):
        """获取页面"""
        if self.page is None:
            context = self._get_context()
            self.page = context.new_page()
        return self.page

    def _save_cookies(self, cookies: List[Dict]):
        """保存Cookie到文件"""
        cookie_path = Path(__file__).parent / self.cookie_file
        with open(cookie_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)
        print(f"Cookie已保存到: {cookie_path}")

    def _load_cookies(self) -> Optional[List[Dict]]:
        """从文件加载Cookie"""
        cookie_path = Path(__file__).parent / self.cookie_file
        if not cookie_path.exists():
            return None

        with open(cookie_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_tokens(self, tokens: Dict):
        """保存Token到文件"""
        token_path = Path(__file__).parent / self.token_file
        with open(token_path, 'w', encoding='utf-8') as f:
            json.dump(tokens, f, ensure_ascii=False, indent=2)
        print(f"Token已保存到: {token_path}")

    def _load_tokens(self) -> Optional[Dict]:
        """从文件加载Token"""
        token_path = Path(__file__).parent / self.token_file
        if not token_path.exists():
            return None

        with open(token_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def login(self, username: str = None, password: str = None) -> bool:
        """
        执行登录操作

        Args:
            username: 用户名（可选，默认使用配置中的用户名）
            password: 密码（可选，默认使用配置中的密码）

        Returns:
            bool: 登录是否成功
        """
        # 如果没有提供用户名密码，使用配置文件中的
        username = username or self.username
        password = password or self.password

        # 先尝试加载已保存的Cookie
        cookies = self._load_cookies()
        if cookies:
            print("尝试使用已保存的Cookie...")
            if self._try_login_with_cookies(cookies):
                print("使用Cookie登录成功！")
                return True
            else:
                print("Cookie已过期，需要重新登录")

        # 如果Cookie登录失败，尝试用户名密码登录
        if username and password:
            print("尝试用户名密码登录...")
            if self._login_with_credentials(username, password):
                print("登录成功！")
                return True

        # 用户名密码登录失败，使用二维码登录
        print("使用二维码扫码登录...")
        return self._login_with_qrcode()

    def _try_login_with_cookies(self, cookies: List[Dict]) -> bool:
        """尝试使用Cookie登录"""
        try:
            page = self._get_page()

            # 访问抖音直播创作者服务平台
            page.goto('https://compass.jinritemai.com/', wait_until='networkidle', timeout=30000)

            # 添加Cookie
            context = self._get_context()
            context.add_cookies(cookies)

            # 刷新页面检查登录状态
            page.reload(wait_until='networkidle', timeout=30000)

            # 检查是否登录成功
            return self.is_logged_in()

        except Exception as e:
            print(f"Cookie登录失败: {e}")
            return False

    def _login_with_credentials(self, username: str, password: str) -> bool:
        """使用用户名密码登录"""
        try:
            page = self._get_page()

            # 访问抖音登录页面
            page.goto('https://www.douyin.com/login/', wait_until='networkidle', timeout=30000)

            # 检查是否有用户名密码登录选项
            # 抖音可能显示二维码或用户名密码登录
            time.sleep(2)

            # 查找登录方式切换按钮（如果有）
            try:
                # 点击"账号密码登录"
                login_with_password = page.locator('text="账号密码登录"')
                if login_with_password.is_visible():
                    login_with_password.click()
                    time.sleep(1)
            except:
                pass

            # 输入用户名
            page.fill('input[name="loginId"], input[type="text"], input[placeholder*="手机号"], input[placeholder*="抖音号"]',
                     username, timeout=10000)

            # 输入密码
            page.fill('input[type="password"]', password, timeout=10000)

            # 点击登录按钮
            page.click('button[type="submit"], button:has-text("登录")', timeout=10000)

            # 等待登录结果
            time.sleep(3)

            # 检查是否需要验证码
            if self._handle_verification():
                print("需要手动处理验证码")
                return False

            # 检查登录是否成功
            return self.is_logged_in()

        except Exception as e:
            print(f"用户名密码登录失败: {e}")
            return False

    def _login_with_qrcode(self) -> bool:
        """使用二维码扫码登录"""
        try:
            page = self._get_page()

            # 访问抖音登录页面
            page.goto('https://www.douyin.com/login/', wait_until='networkidle', timeout=30000)

            time.sleep(2)

            # 等待二维码加载
            qrcode_img = page.locator('img[src*="qrcode"], .qrcode img')
            if qrcode_img.is_visible():
                print("请使用抖音APP扫描二维码登录")
                print("等待扫码中...")

                # 等待登录成功（最多120秒）
                max_wait = 120
                start_time = time.time()
                while time.time() - start_time < max_wait:
                    if self.is_logged_in():
                        print("二维码登录成功！")
                        return True
                    time.sleep(2)

                print("二维码登录超时")
                return False
            else:
                print("未找到二维码")
                return False

        except Exception as e:
            print(f"二维码登录失败: {e}")
            return False

    def _handle_verification(self) -> bool:
        """
        处理验证码

        Returns:
            bool: 是否需要手动处理
        """
        page = self._get_page()

        try:
            # 检查是否有滑块验证码
            slider = page.locator('.nc_wrapper, .geetest_slider, #nc_1_n1z')
            if slider.is_visible():
                print("检测到滑块验证码，需要手动处理")
                return True

            # 检查是否有图片验证码
            captcha = page.locator('.captcha, input[placeholder*="验证码"]')
            if captcha.is_visible():
                print("检测到图片验证码，需要手动处理")
                return True

            return False

        except:
            return False

    def is_logged_in(self) -> bool:
        """
        检查当前登录状态

        Returns:
            bool: 是否已登录
        """
        try:
            page = self._get_page()

            # 访问直播大屏页面检查登录状态
            page.goto('https://compass.jinritemai.com/', wait_until='networkidle', timeout=15000)

            # 检查是否有登录按钮（未登录状态）
            login_btn = page.locator('text="登录", text="立即登录"')
            if login_btn.is_visible():
                self._is_logged_in = False
                return False

            # 检查是否有用户头像或用户名（已登录状态）
            user_info = page.locator('.user-info, .avatar, [class*="user"], [class*="profile"]')
            if user_info.is_visible(timeout=3000):
                self._is_logged_in = True
                return True

            # 通过Cookie判断
            cookies = self._get_cookies()
            if cookies:
                # 检查关键Cookie是否存在
                cookie_names = [c['name'] for c in cookies]
                if 'sessionid' in cookie_names or 'passport_csrf_token' in cookie_names:
                    self._is_logged_in = True
                    return True

            self._is_logged_in = False
            return False

        except Exception as e:
            print(f"检查登录状态失败: {e}")
            self._is_logged_in = False
            return False

    def get_cookies(self) -> List[Dict]:
        """
        获取当前浏览器的Cookie

        Returns:
            List[Dict]: Cookie列表
        """
        try:
            context = self._get_context()
            cookies = context.cookies()
            return cookies
        except Exception as e:
            print(f"获取Cookie失败: {e}")
            return []

    def get_tokens(self) -> Dict:
        """
        获取认证Token

        Returns:
            Dict: Token信息
        """
        tokens = {}

        try:
            page = self._get_page()

            # 从LocalStorage获取Token
            local_storage = page.evaluate("""() => {
                let items = {};
                for (let i = 0; i < localStorage.length; i++) {
                    let key = localStorage.key(i);
                    items[key] = localStorage.getItem(key);
                }
                return items;
            }""")

            # 提取常见的Token字段
            for key, value in local_storage.items():
                if 'token' in key.lower() or 'csrf' in key.lower() or 'auth' in key.lower():
                    tokens[key] = value

            # 从Cookie中提取CSRF Token
            cookies = self.get_cookies()
            for cookie in cookies:
                if 'csrf' in cookie['name'].lower():
                    tokens['csrf_token'] = cookie['value']
                    tokens['csrf_cookie'] = cookie['name']

            return tokens

        except Exception as e:
            print(f"获取Token失败: {e}")
            return tokens

    def save_login_state(self):
        """保存当前登录状态"""
        # 保存Cookie
        cookies = self.get_cookies()
        if cookies:
            self._save_cookies(cookies)

        # 保存Token
        tokens = self.get_tokens()
        if tokens:
            self._save_tokens(tokens)

        print("登录状态已保存")

    def refresh_login(self) -> bool:
        """
        刷新登录状态，如果已失效则重新登录

        Returns:
            bool: 刷新是否成功
        """
        if not self.is_logged_in():
            print("登录已失效，正在重新登录...")
            return self.login()
        return True

    def close(self):
        """关闭浏览器"""
        try:
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            print(f"关闭浏览器失败: {e}")
        finally:
            self.browser = None
            self.context = None
            self.page = None
            self.playwright = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def main():
    """主函数 - 测试登录功能"""
    print("=" * 50)
    print("抖音直播数据获取系统 - 登录模块测试")
    print("=" * 50)

    with LoginManager() as manager:
        # 执行登录
        success = manager.login()

        if success:
            print("\n登录成功！")

            # 保存登录状态
            manager.save_login_state()

            # 获取Cookie和Token
            cookies = manager.get_cookies()
            tokens = manager.get_tokens()

            print(f"\n获取到 {len(cookies)} 个Cookie")
            print(f"获取到 {len(tokens)} 个Token")

        else:
            print("\n登录失败，请检查网络或重新尝试")


if __name__ == "__main__":
    main()
