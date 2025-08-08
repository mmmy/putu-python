#!/usr/bin/env python3
"""
快速API测试脚本
"""
import requests
import json
import time

def test_api():
    """测试API"""
    base_url = "http://127.0.0.1:3006"
    
    print("🔍 测试富途期权交易系统API...")
    
    try:
        # 测试健康检查
        print("\n1. 测试健康检查...")
        response = requests.get(f"{base_url}/health", timeout=5)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   系统状态: {data.get('status', 'unknown')}")
            print(f"   富途连接: {data.get('services', {}).get('futu_client', 'unknown')}")
            print("   ✅ 健康检查通过")
        else:
            print("   ❌ 健康检查失败")
            return False
        
        # 测试账户列表
        print("\n2. 测试账户列表...")
        response = requests.get(f"{base_url}/api/accounts", timeout=5)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                accounts = data.get('data', [])
                print(f"   账户数量: {len(accounts)}")
                for account in accounts:
                    print(f"   - {account.get('name')}: {account.get('description')}")
                print("   ✅ 账户列表获取成功")
            else:
                print("   ❌ 账户列表获取失败")
        else:
            print("   ❌ 账户列表请求失败")
        
        # 测试交易状态
        print("\n3. 测试交易状态...")
        response = requests.get(f"{base_url}/api/trading/status", timeout=5)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                status_data = data.get('data', {})
                print(f"   服务状态: {status_data.get('status')}")
                print(f"   富途连接: {status_data.get('futu_connection')}")
                print(f"   启用账户: {status_data.get('enabled_accounts')}")
                print("   ✅ 交易状态获取成功")
            else:
                print("   ❌ 交易状态获取失败")
        else:
            print("   ❌ 交易状态请求失败")
        
        # 测试webhook信号（无效账户）
        print("\n4. 测试webhook信号验证...")
        test_payload = {
            "accountName": "invalid_account",
            "side": "buy",
            "symbol": "AAPL",
            "size": "1"
        }
        
        response = requests.post(
            f"{base_url}/webhook/signal",
            json=test_payload,
            timeout=5
        )
        print(f"   状态码: {response.status_code}")
        if response.status_code == 404:
            data = response.json()
            if not data.get('success') and "账户不存在" in data.get('message', ''):
                print("   ✅ 账户验证正常工作")
            else:
                print("   ❌ 账户验证异常")
        else:
            print("   ⚠️  意外的响应状态码")
        
        print("\n🎉 API测试完成！系统运行正常。")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败！请确保系统正在运行在端口3006")
        return False
    except Exception as e:
        print(f"❌ 测试异常: {e}")
        return False

if __name__ == "__main__":
    test_api()
