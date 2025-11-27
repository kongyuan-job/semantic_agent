# semantic_agent


## 需求规格说明
使用python + langgraph 实现一个根据语义（见附录示例）和人工指令进行业务智能操作的AI Agent。

### 场景举例：

1. 人工录入指令：发运订单xxx 
2. LLM根据语义推理规划任务
3. 实际执行任务


### AI Agent流程设计
参考 langgraph的plan and execute案例设计agent： https://github.com/langchain-ai/langgraph/blob/main/docs/docs/tutorials/plan-and-execute/plan-and-execute.ipynb
1. 先通过用户的输入 + 语义文件（见附录示例），使用LLM识别出涉及的 object列表和action列表；
2. LLM规划一个业务流程执行清单；
3. 按照执行清单执行任务；

object & action说明：
object表示对象：需要根据用户问题中的条件，查询出对象（查询对象的方法可以mock, 需要提取查询条件进行查询），
action表示执行某个操作：action的方法的实现可以mock。但执行之前，需要查询condition前置条件，满足了才能执行。 注意：condition中可以也涉及object和action,需要在这里递归找到对应的object和action并开启一个子agent执行，获取结果。

### 流程图

![img.png](img.png)

### 附录

#### 语义son文件示例：
```json
{
  "object_type": [
    {
      "metadata": {
        "name": "销售订单",
        "description": "记录客户订购商品信息的业务单据，主要包括客户信息，订购日期，送货地址",
        "aliases": "订单\n客户PO"
      },
      "semantic_info": [
        {
          "properties": {
            "propertyen": "order_number",
            "propertycn": "销售订单号",
            "datatype": "String",
            "propertystatus": "active"
          }
        },
        {
          "properties": {
            "propertyen": "customer_code",
            "propertycn": "客户编码",
            "datatype": "String",
            "propertystatus": "active"
          }
        },
        {
          "properties": {
            "propertyen": "customer_name",
            "propertycn": "客户名称",
            "datatype": "String",
            "propertystatus": "active"
          }
        },
        {
          "properties": {
            "propertyen": "order_date",
            "propertycn": "订购日期",
            "datatype": "String",
            "propertystatus": "active"
          }
        },
        {
          "properties": {
            "propertyen": "sku_code",
            "propertycn": "商品编码",
            "datatype": "String",
            "propertystatus": "active"
          }
        }
      ]
    },
    {
      "metadata": {
        "name": "库存",
        "description": "记录商品库存数量的数据，主要包括商品编码，商品数据量，",
        "aliases": "订单\n客户PO"
      },
      "semantic_info": [
        {
          "properties": {
            "propertyen": "sku_code",
            "propertycn": "商品编码",
            "datatype": "String",
            "propertystatus": "active"
          }
        },
        {
          "properties": {
            "propertyen": "sku_count",
            "propertycn": "商品库存数量",
            "datatype": "String",
            "propertystatus": "active"
          }
        }
      ]
    }
  ],
  "action_type": [
    {
      "metadata": {
        "name": "查询销售订单列表",
        "condition": "",
        "description": "用于查询已确定，未发送的所有订单清单，仅返回订单号"
      },
      "input_params": []
    },
    {
      "metadata": {
        "name": "查询销售订单详情",
        "condition": "",
        "description": "用于查询已确定，未发送的所有订单清单，仅返回订单号"
      },
      "input_params": [
        {
          "name": "order_number",
          "description": "销售订单号",
          "type": "String"
        }
      ]
    },
    {
      "metadata": {
        "name": "发送订单",
        "condition": "检查订单商品数小于库存商品数，才能发送订单",
        "description": "用于查询已确定，未发送的所有订单清单，仅返回订单号"
      },
      "input_params": [
        {
          "name": "order_number",
          "description": "销售订单号",
          "type": "String"
        }]
    },
    {
      "metadata": {
        "name": "查询商品库存数量",
        "condition": "",
        "description": "用于查询库存中商品的数量"
      },
      "input_params": [
        {
          "name": "sku_code",
          "description": "商品编码",
          "type": "String"
        }]
    }
  ]
}
```

#### requirements.txt
```text
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.7.4
langchain-core==0.3.15
langchain==0.3.3
langchain-openai==0.2.0
langgraph==0.6.10
python-dotenv==1.0.0
```