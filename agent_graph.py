"""LangGraph工作流：实现plan and execute流程"""
from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, END
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.tools import Tool
from models import TaskPlanStructured, ExecutionStep, IdentifiedObject, IdentifiedAction, ExecutionResult
from llm_service import LLMService
from executor import Executor


class AgentState(TypedDict):
    """Agent状态"""
    user_input: str
    objects: list
    actions: list
    task_plan: Optional[TaskPlanStructured]
    execution_results: dict
    execution_history: list  # 执行历史，包含前面步骤的结果
    current_step: int
    total_steps: int
    final_result: str


class SemanticAgent:
    """语义Agent"""
    
    def __init__(self, llm_service: LLMService, executor: Executor):
        """
        初始化Agent
        
        Args:
            llm_service: LLM服务
            executor: 执行器
        """
        self.llm_service = llm_service
        self.executor = executor
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(AgentState)
        
        # 添加节点
        workflow.add_node("identify", self._identify_node)
        workflow.add_node("plan", self._plan_node)
        workflow.add_node("execute", self._execute_node)
        
        # 设置入口
        workflow.set_entry_point("identify")
        
        # 添加边
        workflow.add_edge("identify", "plan")
        workflow.add_edge("plan", "execute")
        workflow.add_edge("execute", END)
        
        return workflow.compile()
    
    def _identify_node(self, state: AgentState) -> AgentState:
        """识别节点：识别object和action"""
        user_input = state["user_input"]
        
        objects, actions = self.llm_service.identify_objects_and_actions(user_input)
        
        state["objects"] = objects
        state["actions"] = actions
        
        print(f"\n[识别阶段] 识别出 {len(objects)} 个对象，{len(actions)} 个操作")
        for obj in objects:
            print(f"  - 对象: {obj.object_name}, 查询条件: {obj.query_conditions}")
        for action in actions:
            print(f"  - 操作: {action.action_name}, 参数: {action.input_params}")
        
        return state
    
    def _plan_node(self, state: AgentState) -> AgentState:
        """规划节点：规划任务执行顺序"""
        user_input = state["user_input"]
        objects = state["objects"]
        actions = state["actions"]
        
        task_plan = self.llm_service.plan_tasks(user_input, objects, actions)
        state["task_plan"] = task_plan
        state["total_steps"] = len(task_plan.execution_steps)
        state["current_step"] = 0
        state["execution_results"] = {}
        state["execution_history"] = []
        
        print(f"\n[规划阶段] 规划了 {state['total_steps']} 个执行步骤")
        for i, step in enumerate(task_plan.execution_steps, 1):
            depends_str = f" (依赖步骤: {step.depends_on})" if step.depends_on else ""
            tools_str = f" [工具: {', '.join(step.tools)}]" if step.tools else ""
            print(f"  {i}. {step.step_type}:{step.name} 参数: {step.params}{depends_str}{tools_str}")
        
        return state
    
    def _execute_node(self, state: AgentState) -> AgentState:
        """执行节点：按计划执行任务（使用ReAct模式）"""
        task_plan = state["task_plan"]
        execution_steps = task_plan.execution_steps
        execution_results = state.get("execution_results", {})
        execution_history = state.get("execution_history", [])
        
        print(f"\n[执行阶段] 开始执行任务...")
        
        # 获取所有tools
        tools = self.executor.get_tools()
        tools_dict = {tool.name: tool for tool in tools}
        
        for step_idx, step in enumerate(execution_steps):
            print(f"\n执行步骤 {step_idx + 1}: {step.step_type}:{step.name}")
            
            # 构建前面步骤的执行结果上下文
            previous_results = {}
            for dep_idx in step.depends_on:
                if dep_idx < len(execution_history):
                    prev_step = execution_history[dep_idx]
                    step_key = f"{prev_step['step_type']}:{prev_step['name']}"
                    if step_key in execution_results:
                        previous_results[step_key] = execution_results[step_key].result
            
            # 将前面所有步骤的结果也加入上下文
            for hist_step in execution_history:
                step_key = f"{hist_step['step_type']}:{hist_step['name']}"
                if step_key in execution_results:
                    previous_results[step_key] = execution_results[step_key].result
            
            # 使用ReAct模式执行步骤
            if step.step_type == "object":
                # 执行对象查询
                identified_object = IdentifiedObject(
                    object_name=step.name,
                    query_conditions=step.params
                )
                result = self.executor.query_object(identified_object)
                execution_results[f"step_{step_idx}"] = result
                execution_history.append({
                    "step_type": step.step_type,
                    "name": step.name,
                    "params": step.params
                })
                
                if result.success:
                    print(f"  ✓ 查询成功: {result.result}")
                else:
                    print(f"  ✗ 查询失败: {result.error}")
            
            elif step.step_type == "action":
                # 使用ReAct模式执行操作
                action_name = step.name
                
                # 如果步骤中列出了tools，使用ReAct模式动态调用
                if step.tools and len(step.tools) > 0:
                    # 获取步骤中指定的tools
                    step_tools = [tools_dict[tool_name] for tool_name in step.tools if tool_name in tools_dict]
                    
                    if step_tools:
                        # 使用ReAct模式，让LLM决定如何调用工具
                        result = self._execute_with_react(
                            action_name=action_name,
                            params=step.params,
                            tools=step_tools,
                            previous_results=previous_results
                        )
                    else:
                        # 如果指定的工具不存在，直接执行action
                        identified_action = IdentifiedAction(
                            action_name=action_name,
                            input_params=self._resolve_params(step.params, previous_results)
                        )
                        result = self.executor.execute_action(identified_action, previous_results)
                else:
                    # 没有指定tools，直接执行action
                    identified_action = IdentifiedAction(
                        action_name=action_name,
                        input_params=self._resolve_params(step.params, previous_results)
                    )
                    result = self.executor.execute_action(identified_action, previous_results)
                
                if result.success:
                    print(f"  ✓ 执行成功: {result.result}")
                else:
                    print(f"  ✗ 执行失败: {result.error}")
                
                execution_results[f"step_{step_idx}"] = result
                execution_history.append({
                    "step_type": step.step_type,
                    "name": step.name,
                    "params": step.params
                })
        
        state["execution_results"] = execution_results
        state["execution_history"] = execution_history
        
        # 生成最终结果
        if all(r.success for r in execution_results.values()):
            state["final_result"] = "所有任务执行成功！"
            print(f"\n[完成] {state['final_result']}")
        else:
            failed_steps = [f"步骤{i+1}" for i, r in enumerate(execution_results.values()) if not r.success]
            state["final_result"] = f"部分任务执行失败: {', '.join(failed_steps)}"
            print(f"\n[失败] {state['final_result']}")
        
        return state
    
    def _execute_with_react(self, action_name: str, params: dict, tools: List[Tool], 
                           previous_results: dict) -> ExecutionResult:
        """
        使用ReAct模式执行action，动态传入tools给LLM
        
        Args:
            action_name: 操作名称
            params: 参数
            tools: 工具列表
            previous_results: 前面步骤的结果
            
        Returns:
            执行结果
        """
        try:
            # 构建上下文信息
            context_str = "\n".join([
                f"- {key}: {value}"
                for key, value in previous_results.items()
            ])
            
            # 构建工具信息字符串
            tools_info = "\n".join([
                f"- {tool.name}: {tool.description}"
                for tool in tools
            ])
            
            # 绑定tools到LLM
            llm_with_tools = self.llm_service.llm.bind_tools(tools)
            
            # 初始化消息列表
            messages = [
                HumanMessage(content=f"""需要执行操作：{action_name}

可用工具：
{tools_info}

前面步骤的执行结果：
{context_str}

操作参数：{params}

请根据操作需求和前面步骤的结果，决定如何调用工具来完成操作。如果需要调用多个工具，可以依次调用。""")
            ]
            
            # ReAct循环
            max_iterations = 5
            iteration = 0
            
            while iteration < max_iterations:
                # 调用LLM
                response = llm_with_tools.invoke(messages)
                messages.append(response)
                
                # 检查是否有工具调用
                if hasattr(response, 'tool_calls') and response.tool_calls:
                    # 执行工具调用
                    for tool_call in response.tool_calls:
                        tool_name = tool_call.get("name", "")
                        tool_args = tool_call.get("args", {})
                        
                        # 找到对应的工具
                        tool = next((t for t in tools if t.name == tool_name), None)
                        if tool:
                            try:
                                # 执行工具
                                tool_result = tool.invoke(tool_args)
                                # 添加工具结果到消息
                                messages.append(ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call.get("id", "")
                                ))
                                print(f"    → 调用工具 {tool_name}: {tool_result}")
                            except Exception as e:
                                messages.append(ToolMessage(
                                    content=f"错误: {str(e)}",
                                    tool_call_id=tool_call.get("id", "")
                                ))
                                print(f"    ✗ 工具 {tool_name} 执行失败: {str(e)}")
                        else:
                            messages.append(ToolMessage(
                                content=f"错误: 未找到工具 {tool_name}",
                                tool_call_id=tool_call.get("id", "")
                            ))
                else:
                    # 没有工具调用，完成
                    final_result = response.content
                    return ExecutionResult(
                        success=True,
                        result=final_result,
                        error=None
                    )
                
                iteration += 1
            
            # 如果达到最大迭代次数，返回最后的结果
            return ExecutionResult(
                success=True,
                result=messages[-1].content if messages else "执行完成",
                error=None
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                result=None,
                error=f"ReAct执行失败: {str(e)}"
            )
    
    def _resolve_params(self, params: dict, previous_results: dict) -> dict:
        """
        解析参数，从前面步骤的结果中提取值
        
        Args:
            params: 参数定义
            previous_results: 前面步骤的结果
            
        Returns:
            解析后的参数字典
        """
        resolved_params = {}
        for key, value in params.items():
            # 如果值是字符串且以$开头，表示引用前面步骤的结果
            if isinstance(value, str) and value.startswith("$"):
                ref_path = value[1:]  # 去掉$符号
                # 简单实现：查找previous_results中匹配的键
                for prev_key, prev_value in previous_results.items():
                    if ref_path in prev_key or key in str(prev_value):
                        if isinstance(prev_value, dict):
                            resolved_params[key] = prev_value.get(key, value)
                        elif isinstance(prev_value, list) and len(prev_value) > 0:
                            # 如果是列表，尝试从第一个元素中提取
                            if isinstance(prev_value[0], dict):
                                resolved_params[key] = prev_value[0].get(key, value)
                            else:
                                resolved_params[key] = prev_value[0] if key in str(prev_value[0]) else value
                        else:
                            resolved_params[key] = prev_value
                        break
                else:
                    resolved_params[key] = value
            else:
                resolved_params[key] = value
        return resolved_params
    
    def run(self, user_input: str) -> dict:
        """
        运行Agent
        
        Args:
            user_input: 用户输入
            
        Returns:
            执行结果
        """
        initial_state = {
            "user_input": user_input,
            "objects": [],
            "actions": [],
            "task_plan": None,
            "execution_results": {},
            "execution_history": [],
            "current_step": 0,
            "total_steps": 0,
            "final_result": ""
        }
        
        final_state = self.graph.invoke(initial_state)
        return final_state

