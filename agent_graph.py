"""LangGraph工作流：实现plan and execute流程"""
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from models import TaskPlan, IdentifiedObject, IdentifiedAction, ExecutionResult
from llm_service import LLMService
from executor import Executor


class AgentState(TypedDict):
    """Agent状态"""
    user_input: str
    objects: list
    actions: list
    task_plan: Optional[TaskPlan]
    execution_results: dict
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
        state["total_steps"] = len(task_plan.execution_order)
        state["current_step"] = 0
        state["execution_results"] = {}
        
        print(f"\n[规划阶段] 规划了 {state['total_steps']} 个执行步骤")
        for i, step in enumerate(task_plan.execution_order, 1):
            print(f"  {i}. {step}")
        
        return state
    
    def _execute_node(self, state: AgentState) -> AgentState:
        """执行节点：按计划执行任务"""
        task_plan = state["task_plan"]
        execution_order = task_plan.execution_order
        execution_results = state.get("execution_results", {})
        context = {}
        
        print(f"\n[执行阶段] 开始执行任务...")
        
        for step in execution_order:
            print(f"\n执行步骤: {step}")
            
            if step.startswith("object:"):
                # 执行对象查询
                object_name = step.replace("object:", "")
                identified_object = next(
                    (obj for obj in task_plan.objects if obj.object_name == object_name),
                    None
                )
                
                if identified_object:
                    result = self.executor.query_object(identified_object)
                    execution_results[step] = result
                    context[object_name] = result.result
                    
                    if result.success:
                        print(f"  ✓ 查询成功: {result.result}")
                    else:
                        print(f"  ✗ 查询失败: {result.error}")
                else:
                    print(f"  ✗ 未找到对象: {object_name}")
            
            elif step.startswith("action:"):
                # 执行操作
                action_name = step.replace("action:", "")
                identified_action = next(
                    (action for action in task_plan.actions if action.action_name == action_name),
                    None
                )
                
                if identified_action:
                    result = self.executor.execute_action(identified_action, context)
                    execution_results[step] = result
                    
                    if result.success:
                        print(f"  ✓ 执行成功: {result.result}")
                        context[action_name] = result.result
                    else:
                        print(f"  ✗ 执行失败: {result.error}")
                else:
                    print(f"  ✗ 未找到操作: {action_name}")
        
        state["execution_results"] = execution_results
        
        # 生成最终结果
        if all(r.success for r in execution_results.values()):
            state["final_result"] = "所有任务执行成功！"
            print(f"\n[完成] {state['final_result']}")
        else:
            failed_steps = [step for step, result in execution_results.items() if not result.success]
            state["final_result"] = f"部分任务执行失败: {', '.join(failed_steps)}"
            print(f"\n[失败] {state['final_result']}")
        
        return state
    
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
            "current_step": 0,
            "total_steps": 0,
            "final_result": ""
        }
        
        final_state = self.graph.invoke(initial_state)
        return final_state

