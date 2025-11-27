"""数据模型定义"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class Property(BaseModel):
    """对象属性"""
    propertyen: str = Field(description="属性英文名")
    propertycn: str = Field(description="属性中文名")
    datatype: str = Field(description="数据类型")
    propertystatus: str = Field(description="属性状态")


class ObjectMetadata(BaseModel):
    """对象元数据"""
    name: str = Field(description="对象名称")
    description: str = Field(description="对象描述")
    aliases: str = Field(default="", description="别名，用换行符分隔")


class ObjectType(BaseModel):
    """对象类型"""
    metadata: ObjectMetadata
    semantic_info: List[Dict[str, Property]] = Field(description="语义信息")


class InputParam(BaseModel):
    """输入参数"""
    name: str = Field(description="参数名")
    description: str = Field(description="参数描述")
    type: str = Field(description="参数类型")


class ActionMetadata(BaseModel):
    """操作元数据"""
    name: str = Field(description="操作名称")
    condition: str = Field(default="", description="前置条件")
    description: str = Field(description="操作描述")


class ActionType(BaseModel):
    """操作类型"""
    metadata: ActionMetadata
    input_params: List[InputParam] = Field(default_factory=list, description="输入参数")


class SemanticSchema(BaseModel):
    """语义文件结构"""
    object_type: List[ObjectType] = Field(description="对象类型列表")
    action_type: List[ActionType] = Field(description="操作类型列表")


class IdentifiedObject(BaseModel):
    """识别出的对象"""
    object_name: str = Field(description="对象名称")
    query_conditions: Dict[str, Any] = Field(default_factory=dict, description="查询条件")


class IdentifiedAction(BaseModel):
    """识别出的操作"""
    action_name: str = Field(description="操作名称")
    input_params: Dict[str, Any] = Field(default_factory=dict, description="输入参数")


class TaskPlan(BaseModel):
    """任务计划"""
    objects: List[IdentifiedObject] = Field(description="需要查询的对象列表")
    actions: List[IdentifiedAction] = Field(description="需要执行的操作列表")
    execution_order: List[str] = Field(description="执行顺序，包含object和action的标识")


class ExecutionResult(BaseModel):
    """执行结果"""
    success: bool = Field(description="是否成功")
    result: Any = Field(description="执行结果")
    error: Optional[str] = Field(default=None, description="错误信息")

