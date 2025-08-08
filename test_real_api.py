#!/usr/bin/env python3
"""
测试真实富途API调用
"""
import requests
import json
import time

def test_real_futu_api():
    """测试真实富途API"""
    base_url = "http://127.0.0.1:3006"
    
    print("🔍 测试真实富途API调用...")
    
    # 等待系统启动
    print("等待系统启动...")
    time.sleep(3)
    
    try:
        # 1. 测试健康检查
        print("\n1. 测试健康检查...")
        response = requests.get(f"{base_url}/health", timeout=30)
        print(f"   状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   系统状态: {data.get('status')}")
            print(f"   富途连接: {data.get('services', {}).get('futu_client')}")
            
            if data.get('services', {}).get('futu_client') != 'connected':
                print("   ⚠️  富途OpenD未连接，请确保富途OpenD正在运行")
                return
        else:
            print(f"   ❌ 健康检查失败: {response.status_code}")
            return
        
        # 2. 测试账户列表
        print("\n2. 测试账户列表...")
        response = requests.get(f"{base_url}/api/accounts", timeout=30)
        print(f"   状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                accounts = data.get('data', [])
                print(f"   账户数量: {len(accounts)}")
                
                if not accounts:
                    print("   ⚠️  没有配置的账户")
                    return
                
                # 测试第一个启用的账户
                enabled_accounts = [acc for acc in accounts if acc.get('enabled')]
                if not enabled_accounts:
                    print("   ⚠️  没有启用的账户")
                    return
                
                account_name = enabled_accounts[0]['name']
                print(f"   测试账户: {account_name}")
                
                # 3. 测试账户信息
                print(f"\n3. 测试账户 {account_name} 信息...")
                response = requests.get(f"{base_url}/api/account/{account_name}/info", timeout=60)
                print(f"   状态码: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        info = data.get('data', {})
                        print("   ✅ 账户信息获取成功")
                        print(f"   - 账户ID: {info.get('account_id')}")
                        print(f"   - 交易环境: {info.get('trade_env')}")
                        print(f"   - 总资产: {info.get('total_assets', 'N/A')}")
                        print(f"   - 现金: {info.get('cash', 'N/A')}")
                        print(f"   - 币种: {info.get('currency', 'N/A')}")
                    else:
                        print(f"   ❌ 账户信息获取失败: {data.get('error')}")
                else:
                    print(f"   ❌ 请求失败: {response.status_code}")
                
                # 4. 测试持仓信息
                print(f"\n4. 测试账户 {account_name} 持仓...")
                response = requests.get(f"{base_url}/api/account/{account_name}/positions", timeout=60)
                print(f"   状态码: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        positions = data.get('data', [])
                        print(f"   ✅ 持仓信息获取成功，共 {len(positions)} 个持仓")
                        
                        if positions:
                            for i, pos in enumerate(positions[:3]):  # 只显示前3个
                                print(f"   - 持仓{i+1}: {pos.get('code')} x {pos.get('qty')} (盈亏: {pos.get('unrealized_pl', 0)})")
                        else:
                            print("   - 当前无持仓")
                    else:
                        print(f"   ❌ 持仓信息获取失败: {data.get('error')}")
                else:
                    print(f"   ❌ 请求失败: {response.status_code}")
                
                # 5. 测试订单历史
                print(f"\n5. 测试账户 {account_name} 订单历史...")
                response = requests.get(f"{base_url}/api/account/{account_name}/orders", timeout=60)
                print(f"   状态码: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success'):
                        orders = data.get('data', [])
                        print(f"   ✅ 订单历史获取成功，共 {len(orders)} 个订单")
                        
                        if orders:
                            for i, order in enumerate(orders[:3]):  # 只显示前3个
                                print(f"   - 订单{i+1}: {order.get('code')} {order.get('trd_side')} x {order.get('qty')} ({order.get('order_status')})")
                        else:
                            print("   - 当前无订单历史")
                    else:
                        print(f"   ❌ 订单历史获取失败: {data.get('error')}")
                else:
                    print(f"   ❌ 请求失败: {response.status_code}")
            else:
                print(f"   ❌ 账户列表获取失败: {data.get('error')}")
        else:
            print(f"   ❌ 请求失败: {response.status_code}")
        
        print("\n🎉 真实富途API测试完成！")
        print("💡 请在浏览器中访问 http://127.0.0.1:3006 查看账户信息页面")
        
    except requests.exceptions.Timeout:
        print("❌ 请求超时！")
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败！请确保系统正在运行")
    except Exception as e:
        print(f"❌ 测试异常: {e}")

if __name__ == "__main__":
    test_real_futu_api()
