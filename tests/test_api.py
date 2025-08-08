#!/usr/bin/env python3
"""
富途牛牛期权交易系统API测试套件
"""
import unittest
import json
import requests
import time
from datetime import datetime


class TestFutuOptionsAPI(unittest.TestCase):
    """富途期权交易系统API测试"""
    
    def setUp(self):
        """测试初始化"""
        self.base_url = "http://127.0.0.1:5000"
        self.timeout = 30
        
        # 等待服务启动
        self.wait_for_service()
    
    def wait_for_service(self, max_attempts=10):
        """等待服务启动"""
        for i in range(max_attempts):
            try:
                response = requests.get(f"{self.base_url}/health", timeout=5)
                if response.status_code == 200:
                    print(f"✅ 服务已启动 (尝试 {i+1}/{max_attempts})")
                    return
            except requests.exceptions.ConnectionError:
                if i < max_attempts - 1:
                    print(f"⏳ 等待服务启动... (尝试 {i+1}/{max_attempts})")
                    time.sleep(2)
                else:
                    self.fail("❌ 服务启动超时，请确保系统正在运行")
    
    def test_health_check(self):
        """测试健康检查接口"""
        print("\n🔍 测试健康检查接口...")
        
        response = requests.get(f"{self.base_url}/health", timeout=self.timeout)
        
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("timestamp", data)
        self.assertIn("version", data)
        self.assertIn("services", data)
        
        print(f"✅ 健康检查通过: {data['status']}")
    
    def test_accounts_api(self):
        """测试账户列表接口"""
        print("\n🔍 测试账户列表接口...")
        
        response = requests.get(f"{self.base_url}/api/accounts", timeout=self.timeout)
        
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn("success", data)
        self.assertIn("data", data)
        self.assertTrue(data["success"])
        
        print(f"✅ 账户列表获取成功，共 {len(data['data'])} 个账户")
    
    def test_trading_status(self):
        """测试交易状态接口"""
        print("\n🔍 测试交易状态接口...")
        
        response = requests.get(f"{self.base_url}/api/trading/status", timeout=self.timeout)
        
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn("success", data)
        self.assertIn("data", data)
        self.assertTrue(data["success"])
        
        status_data = data["data"]
        self.assertIn("service", status_data)
        self.assertIn("status", status_data)
        self.assertIn("config", status_data)
        
        print(f"✅ 交易状态获取成功: {status_data['status']}")
    
    def test_webhook_signal_validation(self):
        """测试webhook信号验证"""
        print("\n🔍 测试webhook信号验证...")
        
        # 测试缺少必需字段
        invalid_payload = {
            "accountName": "test_account"
            # 缺少其他必需字段
        }
        
        response = requests.post(
            f"{self.base_url}/webhook/signal",
            json=invalid_payload,
            timeout=self.timeout
        )
        
        self.assertEqual(response.status_code, 400)
        
        data = response.json()
        self.assertFalse(data["success"])
        self.assertIn("缺少必需字段", data["message"])
        
        print("✅ 参数验证正常工作")
    
    def test_webhook_signal_invalid_account(self):
        """测试无效账户"""
        print("\n🔍 测试无效账户...")
        
        payload = {
            "accountName": "invalid_account_name",
            "side": "buy",
            "symbol": "AAPL",
            "size": "1",
            "price": "150.50",
            "marketPosition": "long",
            "prevMarketPosition": "flat"
        }
        
        response = requests.post(
            f"{self.base_url}/webhook/signal",
            json=payload,
            timeout=self.timeout
        )
        
        self.assertEqual(response.status_code, 404)
        
        data = response.json()
        self.assertFalse(data["success"])
        self.assertIn("账户不存在", data["message"])
        
        print("✅ 无效账户检查正常工作")
    
    def test_webhook_signal_valid_payload(self):
        """测试有效的webhook信号"""
        print("\n🔍 测试有效的webhook信号...")
        
        payload = {
            "accountName": "account_1",  # 假设配置文件中有这个账户
            "side": "buy",
            "exchange": "NASDAQ",
            "period": "5",
            "marketPosition": "long",
            "prevMarketPosition": "flat",
            "symbol": "AAPL",
            "price": "150.50",
            "timestamp": str(int(datetime.now().timestamp() * 1000)),
            "size": "1",
            "positionSize": "1",
            "id": "test_order_123",
            "tv_id": 12345,
            "alertMessage": "AAPL Long Signal",
            "comment": "Test signal",
            "qtyType": "fixed",
            "delta1": 0.3,
            "n": 7
        }
        
        response = requests.post(
            f"{self.base_url}/webhook/signal",
            json=payload,
            timeout=self.timeout
        )
        
        # 可能返回200（成功）或其他状态码（账户未配置等）
        data = response.json()
        self.assertIn("success", data)
        self.assertIn("message", data)
        
        if response.status_code == 200:
            print("✅ webhook信号处理成功")
        else:
            print(f"⚠️  webhook信号处理失败: {data['message']}")
            print("   这可能是因为账户未正确配置或富途API连接问题")
    
    def test_invalid_endpoints(self):
        """测试无效的端点"""
        print("\n🔍 测试无效的端点...")
        
        response = requests.get(f"{self.base_url}/invalid/endpoint", timeout=self.timeout)
        self.assertEqual(response.status_code, 404)
        
        data = response.json()
        self.assertFalse(data["success"])
        self.assertIn("接口不存在", data["error"])
        
        print("✅ 404错误处理正常工作")
    
    def test_content_type_validation(self):
        """测试内容类型验证"""
        print("\n🔍 测试内容类型验证...")
        
        # 发送非JSON内容
        response = requests.post(
            f"{self.base_url}/webhook/signal",
            data="invalid data",
            headers={"Content-Type": "text/plain"},
            timeout=self.timeout
        )
        
        self.assertEqual(response.status_code, 400)
        
        data = response.json()
        self.assertFalse(data["success"])
        self.assertIn("JSON格式", data["message"])
        
        print("✅ 内容类型验证正常工作")


class TestFutuOptionsIntegration(unittest.TestCase):
    """富途期权交易系统集成测试"""
    
    def setUp(self):
        """测试初始化"""
        self.base_url = "http://127.0.0.1:5000"
        self.timeout = 30
    
    def test_system_integration(self):
        """测试系统集成"""
        print("\n🔍 测试系统集成...")
        
        # 1. 检查健康状态
        health_response = requests.get(f"{self.base_url}/health", timeout=self.timeout)
        self.assertEqual(health_response.status_code, 200)
        
        # 2. 获取账户列表
        accounts_response = requests.get(f"{self.base_url}/api/accounts", timeout=self.timeout)
        self.assertEqual(accounts_response.status_code, 200)
        
        # 3. 获取交易状态
        status_response = requests.get(f"{self.base_url}/api/trading/status", timeout=self.timeout)
        self.assertEqual(status_response.status_code, 200)
        
        print("✅ 系统集成测试通过")
    
    def test_error_handling(self):
        """测试错误处理"""
        print("\n🔍 测试错误处理...")
        
        # 测试各种错误情况
        test_cases = [
            {
                "name": "空请求体",
                "payload": {},
                "expected_status": 400
            },
            {
                "name": "无效的side参数",
                "payload": {
                    "accountName": "test",
                    "side": "invalid",
                    "symbol": "AAPL",
                    "size": "1"
                },
                "expected_status": 400
            },
            {
                "name": "无效的数量",
                "payload": {
                    "accountName": "test",
                    "side": "buy",
                    "symbol": "AAPL",
                    "size": "-1"
                },
                "expected_status": 400
            }
        ]
        
        for case in test_cases:
            with self.subTest(case=case["name"]):
                response = requests.post(
                    f"{self.base_url}/webhook/signal",
                    json=case["payload"],
                    timeout=self.timeout
                )
                
                self.assertEqual(response.status_code, case["expected_status"])
                
                data = response.json()
                self.assertFalse(data["success"])
                
                print(f"  ✅ {case['name']}: {data['message']}")


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("富途牛牛期权交易系统 - API测试套件")
    print("=" * 60)
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestFutuOptionsAPI))
    suite.addTests(loader.loadTestsFromTestCase(TestFutuOptionsIntegration))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出结果
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✅ 所有测试通过!")
    else:
        print("❌ 部分测试失败!")
        print(f"失败: {len(result.failures)}, 错误: {len(result.errors)}")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
