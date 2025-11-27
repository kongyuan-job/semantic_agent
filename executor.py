"""执行器：执行object查询和action操作"""
from typing import Dict, Any, Optional
from models import ExecutionResult, IdentifiedObject, IdentifiedAction
from semantic_loader import SemanticLoader
from llm_service import LLMService


class Executor:
    """执行器"""
    
    def __init__(self, semantic_loader: SemanticLoader, llm_service: LLMService):
        """
        初始化执行器
        
        Args:
            semantic_loader: 语义加载器
            llm_service: LLM服务（用于递归处理condition）
        """
        self.semantic_loader = semantic_loader
        self.llm_service = llm_service
        # Mock数据存储
        self.mock_data = self._init_mock_data()
    
    def _init_mock_data(self) -> Dict[str, Any]:
        """初始化Mock数据"""
        return {
            "销售订单": [
                {
                    "order_number": "SO001",
                    "customer_code": "C001",
                    "customer_name": "客户A",
                    "order_date": "2024-01-01",
                    "sku_code": "SKU001",
                    "sku_quantity": 10,
                    "status": "已确定"
                },
                {
                    "order_number": "SO002",
                    "customer_code": "C002",
                    "customer_name": "客户B",
                    "order_date": "2024-01-02",
                    "sku_code": "SKU002",
                    "sku_quantity": 5,
                    "status": "已确定"
                }
            ],
            "库存": [
                {
                    "sku_code": "SKU001",
                    "sku_count": 100
                },
                {
                    "sku_code": "SKU002",
                    "sku_count": 50
                }
            ]
        }
    
    def query_object(self, identified_object: IdentifiedObject) -> ExecutionResult:
        """
        查询对象
        
        Args:
            identified_object: 识别的对象
            
        Returns:
            执行结果
        """
        try:
            obj_type = self.semantic_loader.find_object_by_name(identified_object.object_name)
            
            # 从mock数据中查询
            mock_key = identified_object.object_name
            if mock_key not in self.mock_data:
                return ExecutionResult(
                    success=False,
                    result=None,
                    error=f"未找到对象数据: {mock_key}"
                )
            
            all_data = self.mock_data[mock_key]
            
            # 根据查询条件过滤
            filtered_data = all_data
            if identified_object.query_conditions:
                filtered_data = []
                for item in all_data:
                    match = True
                    for key, value in identified_object.query_conditions.items():
                        if key not in item or str(item[key]) != str(value):
                            match = False
                            break
                    if match:
                        filtered_data.append(item)
            
            return ExecutionResult(
                success=True,
                result=filtered_data,
                error=None
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                result=None,
                error=str(e)
            )
    
    def execute_action(self, identified_action: IdentifiedAction, 
                      context: Dict[str, Any] = None) -> ExecutionResult:
        """
        执行操作
        
        Args:
            identified_action: 识别的操作
            context: 执行上下文（包含之前查询的对象结果等）
            
        Returns:
            执行结果
        """
        try:
            action_type = self.semantic_loader.find_action_by_name(identified_action.action_name)
            context = context or {}
            
            # 检查前置条件
            if action_type.metadata.condition:
                condition_result = self._check_condition(
                    action_type.metadata.condition,
                    identified_action,
                    context
                )
                if not condition_result.success:
                    return ExecutionResult(
                        success=False,
                        result=None,
                        error=f"前置条件不满足: {condition_result.error}"
                    )
            
            # 执行操作（Mock实现）
            result = self._execute_action_mock(identified_action, action_type, context)
            
            return ExecutionResult(
                success=True,
                result=result,
                error=None
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                result=None,
                error=str(e)
            )
    
    def _check_condition(self, condition: str, identified_action: IdentifiedAction,
                        context: Dict[str, Any]) -> ExecutionResult:
        """
        检查前置条件（可能涉及递归查询对象和执行操作）
        
        Args:
            condition: 条件描述
            identified_action: 当前操作
            context: 执行上下文
            
        Returns:
            检查结果
        """
        # 使用LLM解析condition，识别其中涉及的object和action
        prompt = f"""根据以下条件描述，识别需要查询的对象和执行的操作：
条件：{condition}
当前操作：{identified_action.action_name}
当前操作参数：{identified_action.input_params}
已执行上下文：{context}

请返回JSON格式，列出需要先执行的对象查询和操作：
{{
    "objects": [{{"object_name": "对象名", "query_conditions": {{}}}}],
    "actions": [{{"action_name": "操作名", "input_params": {{}}}}]
}}"""
        
        # 这里简化处理，实际应该调用LLM
        # 为了演示，我们直接解析常见的condition模式
        condition_lower = condition.lower()
        
        # 检查是否涉及库存查询
        if "库存" in condition or "商品数量" in condition:
            # 需要查询订单详情和库存
            order_number = identified_action.input_params.get("order_number")
            if order_number:
                # 查询订单详情
                order_obj = IdentifiedObject(
                    object_name="销售订单",
                    query_conditions={"order_number": order_number}
                )
                order_result = self.query_object(order_obj)
                if not order_result.success or not order_result.result:
                    return ExecutionResult(
                        success=False,
                        result=None,
                        error="无法查询到订单信息"
                    )
                
                order_data = order_result.result[0] if order_result.result else {}
                sku_code = order_data.get("sku_code")
                sku_quantity = order_data.get("sku_quantity", 0)
                
                # 查询库存
                inventory_obj = IdentifiedObject(
                    object_name="库存",
                    query_conditions={"sku_code": sku_code}
                )
                inventory_result = self.query_object(inventory_obj)
                if not inventory_result.success or not inventory_result.result:
                    return ExecutionResult(
                        success=False,
                        result=None,
                        error="无法查询到库存信息"
                    )
                
                inventory_data = inventory_result.result[0] if inventory_result.result else {}
                sku_count = inventory_data.get("sku_count", 0)
                
                # 检查条件：订单商品数小于库存商品数
                if "小于" in condition or "<" in condition:
                    if sku_quantity >= sku_count:
                        return ExecutionResult(
                            success=False,
                            result=None,
                            error=f"订单商品数量({sku_quantity})不小于库存数量({sku_count})"
                        )
                
                return ExecutionResult(success=True, result=True, error=None)
        
        # 默认通过
        return ExecutionResult(success=True, result=True, error=None)
    
    def _execute_action_mock(self, identified_action: IdentifiedAction,
                            action_type, context: Dict[str, Any]) -> Any:
        """
        Mock执行操作
        
        Args:
            identified_action: 识别的操作
            action_type: 操作类型
            context: 执行上下文
            
        Returns:
            执行结果
        """
        action_name = identified_action.action_name
        
        if action_name == "查询销售订单列表":
            # 返回所有已确定未发送的订单号
            orders = self.mock_data.get("销售订单", [])
            return [order["order_number"] for order in orders if order.get("status") == "已确定"]
        
        elif action_name == "查询销售订单详情":
            order_number = identified_action.input_params.get("order_number")
            orders = self.mock_data.get("销售订单", [])
            for order in orders:
                if order.get("order_number") == order_number:
                    return order
            return None
        
        elif action_name == "发送订单":
            order_number = identified_action.input_params.get("order_number")
            orders = self.mock_data.get("销售订单", [])
            for order in orders:
                if order.get("order_number") == order_number:
                    order["status"] = "已发送"
                    return f"订单 {order_number} 已成功发送"
            return None
        
        elif action_name == "查询商品库存数量":
            sku_code = identified_action.input_params.get("sku_code")
            inventory = self.mock_data.get("库存", [])
            for item in inventory:
                if item.get("sku_code") == sku_code:
                    return item.get("sku_count", 0)
            return 0
        
        else:
            return f"Mock执行操作: {action_name}"

