# 快速开始指南

## 1. 环境准备

### 安装依赖
```bash
pip install -r requirements.txt
```

### 配置API Key
创建 `.env` 文件：
```bash
OPENAI_API_KEY=your_openai_api_key_here
SEMANTIC_FILE=semantic.json
```

## 2. 运行方式

### 方式1：命令行直接执行
```bash
python main.py 发运订单SO001
```

### 方式2：运行示例脚本
```bash
python example_usage.py
```

### 方式3：启动API服务
```bash
python main.py
```

然后在另一个终端调用API：
```bash
curl -X POST "http://localhost:8000/execute" \
     -H "Content-Type: application/json" \
     -d '{"instruction": "发运订单SO001"}'
```

## 3. 测试场景

### 场景1：发运订单
```bash
python main.py 发运订单SO001
```

预期流程：
1. 识别：识别出"销售订单"对象和"发送订单"操作
2. 规划：规划执行顺序（查询订单 → 检查条件 → 发送订单）
3. 执行：
   - 查询订单详情
   - 检查前置条件（订单商品数 < 库存商品数）
     - 递归查询库存
   - 执行发送订单操作

### 场景2：查询订单列表
```bash
python main.py 查询所有待发运的订单
```

## 4. 自定义语义文件

编辑 `semantic.json` 文件，添加你的业务对象和操作定义。

## 5. 扩展执行器

在 `executor.py` 中：
- `query_object()`: 替换为真实的数据库查询
- `_execute_action_mock()`: 替换为真实的业务操作
- `_check_condition()`: 可以扩展使用LLM来解析复杂条件

## 6. 常见问题

### Q: 提示找不到OpenAI API Key
A: 确保在 `.env` 文件中设置了 `OPENAI_API_KEY`

### Q: 提示找不到语义文件
A: 确保 `semantic.json` 文件存在，或通过环境变量 `SEMANTIC_FILE` 指定路径

### Q: 如何查看详细的执行日志？
A: 代码中已经包含了详细的print输出，会显示每个阶段的执行情况

