"""使用示例"""
import os
from dotenv import load_dotenv
from semantic_loader import SemanticLoader
from llm_service import LLMService
from executor import Executor
from agent_graph import SemanticAgent

# 加载环境变量
load_dotenv()


def example_1():
    """示例1：发运订单"""
    print("=" * 60)
    print("示例1：发运订单SO001")
    print("=" * 60)
    
    # 初始化
    semantic_loader = SemanticLoader("semantic.json")
    llm_service = LLMService(semantic_loader)
    executor = Executor(semantic_loader, llm_service)
    agent = SemanticAgent(llm_service, executor)
    
    # 执行
    result = agent.run("发运订单SO001")
    
    print("\n" + "=" * 60)
    print("执行完成")
    print("=" * 60)


def example_2():
    """示例2：查询订单列表"""
    print("=" * 60)
    print("示例2：查询所有待发运的订单")
    print("=" * 60)
    
    # 初始化
    semantic_loader = SemanticLoader("semantic.json")
    llm_service = LLMService(semantic_loader)
    executor = Executor(semantic_loader, llm_service)
    agent = SemanticAgent(llm_service, executor)
    
    # 执行
    result = agent.run("查询所有待发运的订单")
    
    print("\n" + "=" * 60)
    print("执行完成")
    print("=" * 60)


if __name__ == "__main__":
    # 检查API Key
    if not os.getenv("OPENAI_API_KEY"):
        print("警告: 请先设置OPENAI_API_KEY环境变量")
        print("可以在.env文件中设置，或使用以下命令：")
        print("export OPENAI_API_KEY=your_api_key")
        exit(1)
    
    # 运行示例
    example_1()
    print("\n\n")
    example_2()

