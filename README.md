# 语义Agent

基于Python + LangGraph实现的业务智能操作AI Agent，能够根据语义文件和人工指令进行业务操作。

## 功能特性

- 🤖 基于LangGraph的Plan and Execute架构
- 📝 支持语义文件定义业务对象和操作
- 🔍 自动识别用户指令中的对象和操作
- 📋 智能规划任务执行顺序
- ✅ 支持前置条件检查和递归处理
- 🚀 提供RESTful API和命令行两种使用方式

## 项目结构

```
semantic_agent/
├── main.py              # 主程序入口
├── models.py            # 数据模型定义
├── semantic_loader.py   # 语义文件加载器
├── llm_service.py       # LLM服务
├── executor.py          # 执行器（Mock实现）
├── agent_graph.py       # LangGraph工作流
├── semantic.json        # 语义文件示例
├── requirements.txt     # 依赖包
└── README.md           # 说明文档
```

## 安装

1. 克隆项目或下载代码

2. 安装依赖：
```bash
pip install -r requirements.txt
```

3. 配置环境变量：
```bash
# 复制示例文件
cp .env.example .env

# 编辑.env文件，设置你的OpenAI API Key
OPENAI_API_KEY=your_openai_api_key_here
```

## 使用方法

### 方式1：命令行模式

```bash
python main.py 发运订单SO001
```

### 方式2：API服务模式

1. 启动服务：
```bash
python main.py
```

2. 调用API：
```bash
curl -X POST "http://localhost:8000/execute" \
     -H "Content-Type: application/json" \
     -d '{"instruction": "发运订单SO001"}'
```

或使用Python：
```python
import requests

response = requests.post(
    "http://localhost:8000/execute",
    json={"instruction": "发运订单SO001"}
)
print(response.json())
```

## 工作流程

1. **识别阶段**：LLM根据用户指令和语义文件，识别出涉及的object列表和action列表
2. **规划阶段**：LLM规划业务流程执行清单，确定执行顺序
3. **执行阶段**：
   - 按顺序查询对象（object）
   - 执行操作（action），执行前检查前置条件
   - 如果前置条件涉及其他对象或操作，递归处理

## 语义文件格式

语义文件采用JSON格式，定义业务对象类型（object_type）和操作类型（action_type）。

详细格式请参考 `semantic.json` 文件。

## 示例场景

### 场景：发运订单

用户输入：`发运订单SO001`

执行流程：
1. 识别出对象：销售订单（查询条件：order_number=SO001）
2. 识别出操作：发送订单（参数：order_number=SO001）
3. 规划执行顺序：
   - 查询销售订单详情
   - 检查前置条件（订单商品数 < 库存商品数）
     - 查询库存
   - 执行发送订单操作

## 开发说明

- 当前实现中，对象查询和操作执行都是Mock实现
- 实际使用时，需要替换 `executor.py` 中的Mock方法为真实的业务逻辑
- 前置条件的递归处理目前支持简单的模式匹配，复杂场景可以扩展使用LLM解析

## 依赖包

- fastapi: Web框架
- uvicorn: ASGI服务器
- pydantic: 数据验证
- langchain-core: LangChain核心
- langchain: LangChain框架
- langchain-openai: OpenAI集成
- langgraph: LangGraph工作流
- python-dotenv: 环境变量管理

## 许可证

MIT License

