"""LLM服务：用于识别object/action和规划任务"""
from typing import List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from models import IdentifiedObject, IdentifiedAction, TaskPlan, IdentifiedObjectsAndActions, TaskPlanStructured, ExecutionStep
from semantic_loader import SemanticLoader


class LLMService:
    """LLM服务"""
    
    def __init__(self, semantic_loader: SemanticLoader, model_name: str = "deepseek-chat"):
        """
        初始化LLM服务
        
        Args:
            semantic_loader: 语义加载器
            model_name: LLM模型名称
        """
        self.semantic_loader = semantic_loader
        self.llm = ChatOpenAI(model=model_name, temperature=0)
        self.semantic_context = semantic_loader.get_semantic_context()
    
    def identify_objects_and_actions(self, user_input: str) -> tuple[List[IdentifiedObject], List[IdentifiedAction]]:
        """
        识别用户输入中涉及的object和action
        
        Args:
            user_input: 用户输入
            
        Returns:
            (objects, actions) 元组
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个智能业务助手，能够根据用户指令识别出涉及的业务对象和操作。

{semantic_context}

请根据用户指令，识别出涉及的object列表和action列表。"""),
            ("human", "用户指令：{user_input}")
        ])
        
        chain = prompt | self.llm.with_structured_output(IdentifiedObjectsAndActions)
        response = chain.invoke({
            "semantic_context": self.semantic_context,
            "user_input": user_input
        })
        
        return response.objects, response.actions
    
    def plan_tasks(self, user_input: str, objects: List[IdentifiedObject], 
                   actions: List[IdentifiedAction]) -> TaskPlanStructured:
        """
        规划任务执行顺序
        
        Args:
            user_input: 用户输入
            objects: 识别出的对象列表
            actions: 识别出的操作列表
            
        Returns:
            任务计划（结构化）
        """
        # 构建对象和操作信息字符串
        objects_info = "\n".join([
            f"- {obj.object_name}: 查询条件 {obj.query_conditions}"
            for obj in objects
        ])
        actions_info = "\n".join([
            f"- {action.action_name}: 输入参数 {action.input_params}"
            for action in actions
        ])
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个任务规划助手，需要根据用户指令和识别出的对象、操作，规划一个合理的执行顺序。

{semantic_context}

执行规则：
1. 先查询对象，再执行操作
2. 如果操作有前置条件，需要先满足前置条件
3. 前置条件中如果涉及其他对象或操作，需要先执行这些对象查询或操作
4. 步骤类型只有两种：object（查询对象）、action（执行操作）
5. 如果步骤依赖前面步骤的结果，需要在depends_on中指定步骤索引（从0开始）
6. 对于action类型的步骤，name应该是操作名称，params应该包含input_params
7. 对于object类型的步骤，name应该是对象名称，params应该包含query_conditions
8. 对于action类型的步骤，如果执行时需要调用工具，可以在tools字段中列出工具名称列表
9. 可用的工具包括：查询销售订单列表、查询销售订单详情、发送订单、查询商品库存数量等"""),
            ("human", """用户指令：{user_input}

识别出的对象：
{objects_info}

识别出的操作：
{actions_info}

请规划执行顺序，返回执行步骤列表。每个步骤应该包含：
- step_type: "object" 或 "action"
- name: 对象名称或操作名称
- params: 参数字典
- depends_on: 依赖的步骤索引列表（如果有依赖）
- tools: 该步骤可能用到的工具名称列表（仅action类型步骤需要，如果不需要工具可以为空列表）""")
        ])
        
        chain = prompt | self.llm.with_structured_output(TaskPlanStructured)
        response = chain.invoke({
            "semantic_context": self.semantic_context,
            "user_input": user_input,
            "objects_info": objects_info,
            "actions_info": actions_info
        })
        
        return response

