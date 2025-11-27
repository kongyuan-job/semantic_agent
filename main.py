"""主程序：启动AI Agent服务"""
import os
import sys
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from semantic_loader import SemanticLoader
from llm_service import LLMService
from executor import Executor
from agent_graph import SemanticAgent

# 加载环境变量
load_dotenv()

# 初始化FastAPI应用
app = FastAPI(title="语义Agent服务", description="基于LangGraph的业务智能操作AI Agent")

# 全局变量
semantic_loader = None
llm_service = None
executor = None
agent = None


class UserRequest(BaseModel):
    """用户请求模型"""
    instruction: str = Field(description="用户指令")


class AgentResponse(BaseModel):
    """Agent响应模型"""
    success: bool
    result: str
    details: dict = None


@app.on_event("startup")
async def startup_event():
    """启动时初始化"""
    global semantic_loader, llm_service, executor, agent
    
    # 检查环境变量
    if not os.getenv("OPENAI_API_KEY"):
        print("警告: 未设置OPENAI_API_KEY环境变量")
    
    # 初始化组件
    semantic_file = os.getenv("SEMANTIC_FILE", "semantic.json")
    semantic_loader = SemanticLoader(semantic_file)
    llm_service = LLMService(semantic_loader)
    executor = Executor(semantic_loader, llm_service)
    agent = SemanticAgent(llm_service, executor)
    
    print("语义Agent服务已启动")


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "语义Agent服务",
        "status": "running"
    }


@app.post("/execute", response_model=AgentResponse)
async def execute_instruction(request: UserRequest):
    """
    执行用户指令
    
    Args:
        request: 用户请求
        
    Returns:
        Agent响应
    """
    try:
        if agent is None:
            raise HTTPException(status_code=500, detail="Agent未初始化")
        
        result = agent.run(request.instruction)
        
        return AgentResponse(
            success=result.get("final_result", "").startswith("所有任务执行成功"),
            result=result.get("final_result", ""),
            details={
                "objects": [obj.dict() for obj in result.get("objects", [])],
                "actions": [action.dict() for action in result.get("actions", [])],
                "execution_steps": [
                    {
                        "step_type": step.step_type,
                        "name": step.name,
                        "params": step.params,
                        "depends_on": step.depends_on
                    }
                    for step in (result.get("task_plan", {}).execution_steps if result.get("task_plan") else [])
                ],
                "execution_results": {
                    k: {
                        "success": v.success,
                        "result": str(v.result) if v.result else None,
                        "error": v.error
                    }
                    for k, v in result.get("execution_results", {}).items()
                }
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行失败: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    
    # 命令行模式
    if len(os.sys.argv) > 1:
        # 直接执行指令
        instruction = " ".join(os.sys.argv[1:])
        
        # 初始化
        semantic_file = os.getenv("SEMANTIC_FILE", "semantic.json")
        semantic_loader = SemanticLoader(semantic_file)
        llm_service = LLMService(semantic_loader)
        executor = Executor(semantic_loader, llm_service)
        agent = SemanticAgent(llm_service, executor)
        
        # 执行
        result = agent.run(instruction)
        print("\n" + "="*50)
        print("最终结果:", result.get("final_result", ""))
    else:
        # 启动API服务
        uvicorn.run(app, host="0.0.0.0", port=8000)
