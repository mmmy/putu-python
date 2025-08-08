#!/usr/bin/env python3
"""
测试演示账户API
"""
import requests
import json
import time

def test_demo_account():
    """测试演示账户"""
    base_url = "http://127.0.0.1:3006"
    account_name = "demo_account"
    
    print("🔍 测试演示账户API...")
    
    # 等待系统启动
    print("等待系统启动...")
    time.sleep(3)
    
    try:
        # 测试账户信息
        print(f"\n1. 测试账户 {account_name} 信息...")
        response = requests.get(f"{base_url}/api/account/{account_name}/info", timeout=60)
        print(f"   状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                info = data.get('data', {})
                print("   ✅ 账户信息获取成功")
                print(f"   - 总资产: ${info.get('total_assets', 0):,.2f}")
                print(f"   - 现金: ${info.get('cash', 0):,.2f}")
                print(f"   - 市值: ${info.get('market_val', 0):,.2f}")
                print(f"   - 未实现盈亏: ${info.get('unrealized_pl', 0):,.2f}")
            else:
                print(f"   ❌ 账户信息获取失败: {data.get('error')}")
        else:
            print(f"   ❌ 请求失败: {response.status_code}")
        
        # 测试持仓信息
        print(f"\n2. 测试账户 {account_name} 持仓...")
        response = requests.get(f"{base_url}/api/account/{account_name}/positions", timeout=60)
        print(f"   状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                positions = data.get('data', [])
                print(f"   ✅ 持仓信息获取成功，共 {len(positions)} 个持仓")
                for i, pos in enumerate(positions):
                    print(f"   - 持仓{i+1}: {pos.get('code')} x {pos.get('qty')} (盈亏: ${pos.get('unrealized_pl', 0):,.2f})")
            else:
                print(f"   ❌ 持仓信息获取失败: {data.get('error')}")
        else:
            print(f"   ❌ 请求失败: {response.status_code}")
        
        # 测试订单历史
        print(f"\n3. 测试账户 {account_name} 订单历史...")
        response = requests.get(f"{base_url}/api/account/{account_name}/orders", timeout=60)
        print(f"   状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                orders = data.get('data', [])
                print(f"   ✅ 订单历史获取成功，共 {len(orders)} 个订单")
                for i, order in enumerate(orders):
                    print(f"   - 订单{i+1}: {order.get('code')} {order.get('trd_side')} x {order.get('qty')} ({order.get('order_status')})")
            else:
                print(f"   ❌ 订单历史获取失败: {data.get('error')}")
        else:
            print(f"   ❌ 请求失败: {response.status_code}")
        
        print("\n🎉 演示账户测试完成！")
        print("💡 请在浏览器中访问 http://127.0.0.1:3006 查看完整的账户信息页面")
        
    except requests.exceptions.Timeout:
        print("❌ 请求超时！系统可能响应较慢")
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败！请确保系统正在运行")
    except Exception as e:
        print(f"❌ 测试异常: {e}")

if __name__ == "__main__":
    test_demo_account()
