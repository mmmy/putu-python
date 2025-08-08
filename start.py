#!/usr/bin/env python3
"""
富途牛牛期权交易系统启动脚本
"""
import os
import sys
from pathlib import Path

def check_environment():
    """检查运行环境"""
    print("检查运行环境...")
    
    # 检查Python版本
    if sys.version_info < (3, 8):
        print("❌ Python版本过低，需要Python 3.8+")
        return False
    
    print(f"✅ Python版本: {sys.version}")
    
    # 检查必要的目录
    dirs_to_create = ['data', 'logs', 'config']
    for dir_name in dirs_to_create:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"✅ 创建目录: {dir_name}")
        else:
            print(f"✅ 目录存在: {dir_name}")
    
    # 检查配置文件
    config_file = Path('config/accounts.yml')
    if not config_file.exists():
        print("⚠️  配置文件不存在，请复制 config/accounts.example.yml 为 config/accounts.yml 并配置")
        return False
    
    print("✅ 配置文件存在")
    
    # 检查环境变量文件
    env_file = Path('.env')
    if not env_file.exists():
        print("⚠️  环境变量文件不存在，请复制 .env.example 为 .env 并配置")
        return False
    
    print("✅ 环境变量文件存在")
    
    return True


def check_dependencies():
    """检查依赖包"""
    print("\n检查依赖包...")
    
    # 包名映射：pip包名 -> 导入名
    required_packages = {
        'flask': 'flask',
        'flask-cors': 'flask_cors',
        'futu-api': 'futu',
        'pandas': 'pandas',
        'numpy': 'numpy',
        'pyyaml': 'yaml',
        'python-dotenv': 'dotenv',
        'requests': 'requests',
        'loguru': 'loguru'
    }

    missing_packages = []

    for pip_name, import_name in required_packages.items():
        try:
            __import__(import_name)
            print(f"✅ {pip_name}")
        except ImportError:
            print(f"❌ {pip_name}")
            missing_packages.append(pip_name)
    
    if missing_packages:
        print(f"\n缺少依赖包: {', '.join(missing_packages)}")
        print("请运行: pip install -r requirements.txt")
        return False
    
    return True


def check_futu_opend():
    """检查富途OpenD连接"""
    print("\n检查富途OpenD连接...")
    
    try:
        import socket
        
        # 检查OpenD端口是否开放
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex(('127.0.0.1', 11111))
        sock.close()
        
        if result == 0:
            print("✅ 富途OpenD连接正常")
            return True
        else:
            print("❌ 富途OpenD连接失败，请确保OpenD已启动并监听127.0.0.1:11111")
            return False
            
    except Exception as e:
        print(f"❌ 检查富途OpenD连接异常: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("富途牛牛期权交易系统 - 启动检查")
    print("=" * 60)
    
    # 环境检查
    if not check_environment():
        print("\n❌ 环境检查失败，请修复后重试")
        return False
    
    # 依赖检查
    if not check_dependencies():
        print("\n❌ 依赖检查失败，请安装缺少的包")
        return False
    
    # 富途OpenD检查
    if not check_futu_opend():
        print("\n⚠️  富途OpenD连接失败，系统可能无法正常工作")
        print("请确保:")
        print("1. 富途OpenD已安装并启动")
        print("2. OpenD监听地址为 127.0.0.1:11111")
        print("3. 已在OpenD中登录富途账户")
        
        choice = input("\n是否继续启动系统? (y/N): ").lower()
        if choice != 'y':
            return False
    
    print("\n" + "=" * 60)
    print("✅ 所有检查通过，启动系统...")
    print("=" * 60)
    
    # 启动主应用
    try:
        from app import app, init_services
        
        # 初始化服务
        init_services()
        
        # 启动Flask应用
        host = os.getenv('HOST', '127.0.0.1')
        port = int(os.getenv('PORT', '5000'))
        debug = os.getenv('DEBUG', 'false').lower() == 'true'
        
        print(f"\n🚀 系统启动成功!")
        print(f"📡 Webhook地址: http://{host}:{port}/webhook/signal")
        print(f"🏥 健康检查: http://{host}:{port}/health")
        print(f"📊 API文档: http://{host}:{port}/api/accounts")
        print("\n按 Ctrl+C 停止系统")
        
        app.run(host=host, port=port, debug=debug)
        
    except KeyboardInterrupt:
        print("\n\n👋 系统已停止")
        return True
    except Exception as e:
        print(f"\n❌ 系统启动失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
