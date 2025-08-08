# VSCode 调试配置指南

## 概述

本项目已配置完整的VSCode调试环境，包括调试配置、任务配置、代码片段等，方便开发和调试富途牛牛期权交易系统。

## 调试配置

### 可用的调试配置

1. **启动富途期权交易系统** - 直接启动主应用进行调试
2. **启动系统（使用start.py）** - 使用启动脚本进行调试
3. **运行API测试** - 调试API测试脚本
4. **运行完整测试套件** - 调试完整的测试套件
5. **调试富途客户端** - 专门调试富途API客户端
6. **调试期权交易逻辑** - 专门调试期权交易逻辑
7. **附加到运行中的进程** - 附加调试到已运行的进程

### 使用方法

1. 打开VSCode
2. 按 `F5` 或点击调试面板的"开始调试"
3. 选择相应的调试配置
4. 设置断点并开始调试

## 调试脚本

### debug_futu_client.py

专门用于调试富途API客户端的脚本，包含：

- 测试富途API连接
- 测试期权链获取
- 测试Delta值期权选择
- 测试账户认证
- 测试持仓获取

**使用方法：**
```bash
# 直接运行
python debug_futu_client.py

# 或在VSCode中选择"调试富途客户端"配置
```

### debug_option_trading.py

专门用于调试期权交易逻辑的脚本，包含：

- 测试信号解析
- 测试期权选择逻辑
- 测试风控逻辑
- 测试完整交易流程

**使用方法：**
```bash
# 直接运行
python debug_option_trading.py

# 或在VSCode中选择"调试期权交易逻辑"配置
```

## 任务配置

### 可用任务

通过 `Ctrl+Shift+P` → `Tasks: Run Task` 可以执行以下任务：

1. **安装依赖** - 安装项目依赖包
2. **启动富途期权交易系统** - 启动主应用
3. **运行API测试** - 执行API测试
4. **运行完整测试套件** - 执行所有测试
5. **检查代码格式** - 使用flake8检查代码
6. **格式化代码** - 使用black格式化代码
7. **清理日志文件** - 清理日志文件
8. **查看实时日志** - 实时查看日志输出
9. **Docker构建镜像** - 构建Docker镜像
10. **Docker启动服务** - 启动Docker服务
11. **Docker停止服务** - 停止Docker服务

## 代码片段

### 可用代码片段

输入以下前缀并按 `Tab` 键可以快速插入代码模板：

1. **futu-log** - 添加日志记录
2. **futu-client** - 初始化富途客户端
3. **option-params** - 创建期权交易参数
4. **webhook-payload** - 创建Webhook信号载荷
5. **config-manager** - 使用配置管理器
6. **database-op** - 数据库操作
7. **wechat-notify** - 企业微信通知
8. **try-except-log** - 异常处理模板
9. **debug-breakpoint** - 添加调试断点
10. **test-function** - 测试函数模板

### 使用示例

```python
# 输入 "futu-log" + Tab
from src.logger import get_logger

log = get_logger("module_name")

log.info("message")
```

## 调试技巧

### 1. 设置断点

- 在代码行号左侧点击设置断点
- 使用 `F9` 切换断点
- 使用 `Ctrl+Shift+F9` 禁用所有断点

### 2. 调试控制

- `F5` - 继续执行
- `F10` - 单步跳过
- `F11` - 单步进入
- `Shift+F11` - 单步跳出
- `Ctrl+Shift+F5` - 重启调试

### 3. 变量查看

- 在调试面板查看变量值
- 在调试控制台输入变量名查看值
- 使用监视表达式监控特定变量

### 4. 调试控制台

在调试控制台中可以：
- 执行Python表达式
- 调用函数
- 修改变量值
- 导入模块

## 环境配置

### Python解释器

确保VSCode使用正确的Python解释器：

1. 按 `Ctrl+Shift+P`
2. 输入 "Python: Select Interpreter"
3. 选择项目虚拟环境中的Python

### 环境变量

调试时会自动加载以下环境变量：

```bash
PYTHONPATH=${workspaceFolder}
HOST=127.0.0.1
PORT=3006
DEBUG=true
LOG_LEVEL=DEBUG
```

## 常见问题

### 1. 调试器无法启动

**解决方法：**
- 检查Python解释器路径
- 确保已安装项目依赖
- 检查工作目录设置

### 2. 断点不生效

**解决方法：**
- 确保文件已保存
- 检查断点是否在可执行代码行
- 尝试重启调试会话

### 3. 富途API连接失败

**解决方法：**
- 确保富途OpenD已启动
- 检查连接地址和端口
- 验证网络连接

### 4. 模块导入错误

**解决方法：**
- 检查PYTHONPATH设置
- 确保项目结构正确
- 重启VSCode

## 性能调试

### 1. 内存使用

使用内存分析器：
```python
import tracemalloc
tracemalloc.start()

# 你的代码

current, peak = tracemalloc.get_traced_memory()
print(f"当前内存使用: {current / 1024 / 1024:.1f} MB")
print(f"峰值内存使用: {peak / 1024 / 1024:.1f} MB")
tracemalloc.stop()
```

### 2. 执行时间

使用时间分析：
```python
import time
import cProfile

def profile_function():
    # 你的代码
    pass

# 简单计时
start_time = time.time()
profile_function()
end_time = time.time()
print(f"执行时间: {end_time - start_time:.2f} 秒")

# 详细分析
cProfile.run('profile_function()')
```

## 日志调试

### 1. 调整日志级别

在调试时可以设置更详细的日志级别：

```python
import logging
logging.getLogger().setLevel(logging.DEBUG)
```

### 2. 查看实时日志

使用VSCode任务"查看实时日志"或命令行：

```bash
# Linux/macOS
tail -f logs/futu_options.log

# Windows
Get-Content logs/futu_options.log -Wait -Tail 50
```

## 远程调试

### 1. 启用远程调试

在代码中添加：
```python
import debugpy
debugpy.listen(5678)
debugpy.wait_for_client()  # 可选：等待调试器连接
```

### 2. 连接远程调试

使用"附加到运行中的进程"配置连接到远程进程。

## 最佳实践

1. **使用有意义的断点** - 在关键逻辑处设置断点
2. **利用条件断点** - 在特定条件下才触发断点
3. **使用日志断点** - 输出调试信息而不停止执行
4. **分步调试** - 逐步执行代码理解执行流程
5. **监视关键变量** - 使用监视表达式跟踪重要变量
6. **保存调试配置** - 为不同场景创建专门的调试配置

## 扩展推荐

建议安装以下VSCode扩展以获得更好的调试体验：

- **Python** - Python语言支持
- **Python Debugger** - 增强的Python调试功能
- **Error Lens** - 行内显示错误和警告
- **GitLens** - Git增强功能
- **Docker** - Docker支持
- **YAML** - YAML文件支持
- **REST Client** - API测试工具
