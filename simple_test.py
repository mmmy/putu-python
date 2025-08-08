#!/usr/bin/env python3
"""
简单的API测试
"""
import requests
import time

def test_simple():
    """简单测试"""
    base_url = "http://127.0.0.1:3006"
    
    print("等待系统启动...")
    time.sleep(5)
    
    try:
        print("测试健康检查...")
        response = requests.get(f"{base_url}/health", timeout=30)
        print(f"健康检查状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"系统状态: {data.get('status')}")
            print(f"富途连接: {data.get('services', {}).get('futu_client')}")
            print("✅ 健康检查成功")
        
        print("\n测试账户列表...")
        response = requests.get(f"{base_url}/api/accounts", timeout=30)
        print(f"账户列表状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                accounts = data.get('data', [])
                print(f"账户数量: {len(accounts)}")
                for account in accounts:
                    print(f"- {account.get('name')}: {account.get('description')}")
                print("✅ 账户列表成功")
        
        print("\n✅ 基本API测试完成")
        print("💡 请在浏览器中访问 http://127.0.0.1:3006 查看账户信息页面")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    test_simple()
