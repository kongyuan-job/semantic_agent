"""语义文件加载器"""
import json
from typing import Dict, List, Optional
from models import SemanticSchema, ObjectType, ActionType


class SemanticLoader:
    """加载和解析语义文件"""
    
    def __init__(self, semantic_file_path: str):
        """
        初始化语义加载器
        
        Args:
            semantic_file_path: 语义文件路径
        """
        self.semantic_file_path = semantic_file_path
        self.schema: Optional[SemanticSchema] = None
        self._load_semantic_file()
    
    def _load_semantic_file(self):
        """加载语义文件"""
        with open(self.semantic_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.schema = SemanticSchema(**data)
    
    def get_object_types(self) -> List[ObjectType]:
        """获取所有对象类型"""
        return self.schema.object_type if self.schema else []
    
    def get_action_types(self) -> List[ActionType]:
        """获取所有操作类型"""
        return self.schema.action_type if self.schema else []
    
    def find_object_by_name(self, name: str) -> ObjectType:
        """根据名称查找对象类型"""
        for obj_type in self.get_object_types():
            if obj_type.metadata.name == name:
                return obj_type
            # 检查别名
            aliases = obj_type.metadata.aliases.split('\n') if obj_type.metadata.aliases else []
            if name in aliases:
                return obj_type
        raise ValueError(f"未找到对象类型: {name}")
    
    def find_action_by_name(self, name: str) -> ActionType:
        """根据名称查找操作类型"""
        for action_type in self.get_action_types():
            if action_type.metadata.name == name:
                return action_type
        raise ValueError(f"未找到操作类型: {name}")
    
    def get_semantic_context(self) -> str:
        """获取语义上下文，用于LLM提示"""
        context = "## 对象类型定义：\n\n"
        for obj_type in self.get_object_types():
            context += f"### {obj_type.metadata.name}\n"
            context += f"描述: {obj_type.metadata.description}\n"
            if obj_type.metadata.aliases:
                context += f"别名: {obj_type.metadata.aliases}\n"
            context += "属性:\n"
            for info in obj_type.semantic_info:
                for prop in info.values():
                    context += f"  - {prop.propertycn}({prop.propertyen}): {prop.datatype}\n"
            context += "\n"
        
        context += "\n## 操作类型定义：\n\n"
        for action_type in self.get_action_types():
            context += f"### {action_type.metadata.name}\n"
            context += f"描述: {action_type.metadata.description}\n"
            if action_type.metadata.condition:
                context += f"前置条件: {action_type.metadata.condition}\n"
            if action_type.input_params:
                context += "输入参数:\n"
                for param in action_type.input_params:
                    context += f"  - {param.name}({param.description}): {param.type}\n"
            context += "\n"
        
        return context

