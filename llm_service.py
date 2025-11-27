"""LLM服务：用于识别object/action和规划任务"""
import json
from typing import List
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from models import IdentifiedObject, IdentifiedAction, TaskPlan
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

请根据用户指令，识别出涉及的object列表和action列表。
返回JSON格式：
{{
    "objects": [
        {{
            "object_name": "对象名称",
            "query_conditions": {{"属性名": "属性值"}}
        }}
    ],
    "actions": [
        {{
            "action_name": "操作名称",
            "input_params": {{"参数名": "参数值"}}
        }}
    ]
}}"""),
            ("human", "用户指令：{user_input}")
        ])
        
        chain = prompt | self.llm
        response = chain.invoke({
            "semantic_context": self.semantic_context,
            "user_input": user_input
        })
        
        # 解析LLM响应
        content = response.content
        # 尝试提取JSON
        try:
            # 如果响应包含代码块，提取JSON部分
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
            else:
                json_str = content.strip()
            
            data = json.loads(json_str)
            
            objects = [IdentifiedObject(**obj) for obj in data.get("objects", [])]
            actions = [IdentifiedAction(**action) for action in data.get("actions", [])]
            
            return objects, actions
        except Exception as e:
            print(f"解析LLM响应失败: {e}")
            print(f"响应内容: {content}")
            return [], []
    
    def plan_tasks(self, user_input: str, objects: List[IdentifiedObject], 
                   actions: List[IdentifiedAction]) -> TaskPlan:
        """
        规划任务执行顺序
        
        Args:
            user_input: 用户输入
            objects: 识别出的对象列表
            actions: 识别出的操作列表
            
        Returns:
            任务计划
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个任务规划助手，需要根据用户指令和识别出的对象、操作，规划一个合理的执行顺序。

{semantic_context}

执行规则：
1. 先查询对象，再执行操作
2. 如果操作有前置条件，需要先满足前置条件
3. 前置条件中如果涉及其他对象或操作，需要先执行这些对象查询或操作

请规划执行顺序，返回JSON格式：
{{
    "execution_order": ["object:销售订单", "action:查询销售订单详情", "action:发送订单"]
}}

执行顺序中的标识格式：
- 对象：object:对象名称
- 操作：action:操作名称"""),
            ("human", """用户指令：{user_input}

识别出的对象：
{objects_info}

识别出的操作：
{actions_info}

请规划执行顺序。""")
        ])
        
        # 构建对象和操作信息字符串
        objects_info = "\n".join([
            f"- {obj.object_name}: 查询条件 {obj.query_conditions}"
            for obj in objects
        ])
        actions_info = "\n".join([
            f"- {action.action_name}: 输入参数 {action.input_params}"
            for action in actions
        ])
        
        chain = prompt | self.llm
        response = chain.invoke({
            "semantic_context": self.semantic_context,
            "user_input": user_input,
            "objects_info": objects_info,
            "actions_info": actions_info
        })
        
        # 解析响应
        content = response.content
        try:
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
            else:
                json_str = content.strip()
            
            data = json.loads(json_str)
            execution_order = data.get("execution_order", [])
            
            return TaskPlan(
                objects=objects,
                actions=actions,
                execution_order=execution_order
            )
        except Exception as e:
            print(f"解析任务计划失败: {e}")
            print(f"响应内容: {content}")
            # 返回默认计划
            execution_order = []
            for obj in objects:
                execution_order.append(f"object:{obj.object_name}")
            for action in actions:
                execution_order.append(f"action:{action.action_name}")
            
            return TaskPlan(
                objects=objects,
                actions=actions,
                execution_order=execution_order
            )

