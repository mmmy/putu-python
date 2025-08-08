#!/usr/bin/env python3
"""
测试账户信息页面API
"""
import requests
import json

def test_account_apis():
    """测试账户相关API"""
    base_url = "http://127.0.0.1:3006"
    
    print("🔍 测试账户信息页面API...")
    
    try:
        # 1. 测试主页
        print("\n1. 测试主页...")
        response = requests.get(f"{base_url}/", timeout=5)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            print("   ✅ 主页加载成功")
        else:
            print("   ❌ 主页加载失败")
        
        # 2. 测试账户列表
        print("\n2. 测试账户列表...")
        response = requests.get(f"{base_url}/api/accounts", timeout=5)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                accounts = data.get('data', [])
                print(f"   账户数量: {len(accounts)}")
                for account in accounts:
                    print(f"   - {account.get('name')}: {account.get('description')} (启用: {account.get('enabled')})")
                print("   ✅ 账户列表获取成功")
                
                # 测试第一个账户的详细信息
                if accounts:
                    account_name = accounts[0]['name']
                    test_account_details(base_url, account_name)
            else:
                print("   ❌ 账户列表获取失败")
        else:
            print("   ❌ 账户列表请求失败")
        
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败！请确保系统正在运行在端口3006")
    except Exception as e:
        print(f"❌ 测试异常: {e}")


def test_account_details(base_url, account_name):
    """测试账户详细信息"""
    print(f"\n3. 测试账户 {account_name} 详细信息...")
    
    # 测试账户信息
    try:
        response = requests.get(f"{base_url}/api/account/{account_name}/info", timeout=10)
        print(f"   账户信息状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                info = data.get('data', {})
                print(f"   ✅ 账户信息获取成功")
                print(f"   - 账户ID: {info.get('account_id')}")
                print(f"   - 交易环境: {info.get('trade_env')}")
                print(f"   - 交易市场: {info.get('trade_market')}")
                print(f"   - 总资产: {info.get('total_assets', 'N/A')}")
                print(f"   - 现金: {info.get('cash', 'N/A')}")
            else:
                print(f"   ⚠️  账户信息获取失败: {data.get('error')}")
        else:
            print(f"   ⚠️  账户信息请求失败: {response.status_code}")
    except Exception as e:
        print(f"   ❌ 账户信息测试异常: {e}")
    
    # 测试持仓信息
    try:
        response = requests.get(f"{base_url}/api/account/{account_name}/positions", timeout=10)
        print(f"   持仓信息状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                positions = data.get('data', [])
                print(f"   ✅ 持仓信息获取成功，共 {len(positions)} 个持仓")
                for i, pos in enumerate(positions[:3]):  # 只显示前3个
                    print(f"   - 持仓{i+1}: {pos.get('code')} x {pos.get('qty')}")
            else:
                print(f"   ⚠️  持仓信息获取失败: {data.get('error')}")
        else:
            print(f"   ⚠️  持仓信息请求失败: {response.status_code}")
    except Exception as e:
        print(f"   ❌ 持仓信息测试异常: {e}")
    
    # 测试订单历史
    try:
        response = requests.get(f"{base_url}/api/account/{account_name}/orders", timeout=10)
        print(f"   订单历史状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                orders = data.get('data', [])
                print(f"   ✅ 订单历史获取成功，共 {len(orders)} 个订单")
                for i, order in enumerate(orders[:3]):  # 只显示前3个
                    print(f"   - 订单{i+1}: {order.get('code')} {order.get('trd_side')} x {order.get('qty')} ({order.get('order_status')})")
            else:
                print(f"   ⚠️  订单历史获取失败: {data.get('error')}")
        else:
            print(f"   ⚠️  订单历史请求失败: {response.status_code}")
    except Exception as e:
        print(f"   ❌ 订单历史测试异常: {e}")


if __name__ == "__main__":
    test_account_apis()
    print("\n🎉 账户页面API测试完成！")
    print("💡 请在浏览器中访问 http://127.0.0.1:3006 查看账户信息页面")
