#!/usr/bin/env python3
"""
富途牛牛期权交易系统Webhook测试脚本
"""
import json
import requests
from datetime import datetime


def test_webhook_signal():
    """测试webhook信号接口"""
    
    # 测试数据
    test_payload = {
        "accountName": "account_1",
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
        "comment": "Strategy triggered buy signal",
        "qtyType": "fixed",
        "delta1": 0.3,
        "n": 7
    }
    
    # 发送请求
    url = "http://127.0.0.1:5000/webhook/signal"
    
    try:
        print(f"发送测试请求到: {url}")
        print(f"测试数据: {json.dumps(test_payload, indent=2, ensure_ascii=False)}")
        
        response = requests.post(
            url,
            json=test_payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 200:
            print("\n✅ 测试成功!")
        else:
            print("\n❌ 测试失败!")
            
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败! 请确保服务器已启动 (python app.py)")
    except Exception as e:
        print(f"❌ 测试异常: {e}")


def test_health_check():
    """测试健康检查接口"""
    url = "http://127.0.0.1:5000/health"
    
    try:
        print(f"测试健康检查: {url}")
        response = requests.get(url, timeout=10)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 200:
            print("✅ 健康检查通过!")
        else:
            print("❌ 健康检查失败!")
            
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败! 请确保服务器已启动")
    except Exception as e:
        print(f"❌ 测试异常: {e}")


def test_accounts_api():
    """测试账户列表接口"""
    url = "http://127.0.0.1:5000/api/accounts"
    
    try:
        print(f"测试账户列表: {url}")
        response = requests.get(url, timeout=10)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 200:
            print("✅ 账户列表获取成功!")
        else:
            print("❌ 账户列表获取失败!")
            
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败! 请确保服务器已启动")
    except Exception as e:
        print(f"❌ 测试异常: {e}")


def test_trading_status():
    """测试交易状态接口"""
    url = "http://127.0.0.1:5000/api/trading/status"
    
    try:
        print(f"测试交易状态: {url}")
        response = requests.get(url, timeout=10)
        
        print(f"响应状态码: {response.status_code}")
        print(f"响应内容: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        
        if response.status_code == 200:
            print("✅ 交易状态获取成功!")
        else:
            print("❌ 交易状态获取失败!")
            
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败! 请确保服务器已启动")
    except Exception as e:
        print(f"❌ 测试异常: {e}")


def main():
    """主函数"""
    print("=" * 60)
    print("富途牛牛期权交易系统 - API测试")
    print("=" * 60)
    
    print("\n1. 测试健康检查接口")
    print("-" * 40)
    test_health_check()
    
    print("\n2. 测试账户列表接口")
    print("-" * 40)
    test_accounts_api()
    
    print("\n3. 测试交易状态接口")
    print("-" * 40)
    test_trading_status()
    
    print("\n4. 测试Webhook信号接口")
    print("-" * 40)
    test_webhook_signal()
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
