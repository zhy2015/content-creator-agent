import json
from typing import Any, Dict, List
import litellm

from core.models import AgentState, ActionSchema, ActionIntent
from runtime.executor import ActionExecutor

class MainAgent:
    """
    负责将 AgentState 传递给大模型，并解析大模型的返回结果。
    """
    def __init__(self, model_name: str, executor: ActionExecutor):
        self.model_name = model_name
        self.executor = executor

    def _format_tools(self, actions: List[ActionSchema]) -> List[Dict[str, Any]]:
        tools = []
        for action in actions:
            tools.append({
                "type": "function",
                "function": {
                    "name": action.name,
                    "description": action.description,
                    "parameters": action.inputs
                }
            })
        return tools

    def step(self, state: AgentState) -> AgentState:
        """执行一个回合 (Turn)"""
        
        messages = []
        if state.skill_snapshot:
            system_prompt = "You are Hidream Creator, an AI-native content creation Agent.\n\nActive Skills:\n" + "\n".join(state.skill_snapshot)
            messages.append({"role": "system", "content": system_prompt})
            
        messages.extend(state.history)
        tools = self._format_tools(state.available_actions)

        # 调用大模型 (关闭详细日志以保持终端干净)
        response = litellm.completion(
            model=self.model_name,
            messages=messages,
            tools=tools if tools else None,
            tool_choice="auto" if tools else "none",
            # 如果配置了环境变量，litellm 会自动读取
        )
        
        message = response.choices[0].message
        
        # 将助手的原始回复加入历史 (包含可能的文本和工具调用)
        state.history.append(message.model_dump(exclude_none=True))

        # 打印纯文本回复
        if message.content:
            print(f"\n🤖 \033[96m{message.content}\033[0m")

        # 解析并执行 Tool Calls
        if message.tool_calls:
            for tool_call in message.tool_calls:
                func = tool_call.function
                print(f"  \033[93m[⚙️ Executing: {func.name}]\033[0m")
                
                try:
                    args = json.loads(func.arguments)
                except json.JSONDecodeError:
                    args = {}
                    
                intent = ActionIntent(
                    action_name=func.name,
                    parameters=args
                )
                
                # 执行 Action
                result = self.executor.execute(intent)
                
                # 截断过长的输出以防止撑爆 Context
                result_str = json.dumps(result, ensure_ascii=False)
                if len(result_str) > 2000:
                    result_str = result_str[:2000] + "... (truncated)"
                
                # 将结果写回历史
                state.history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": func.name,
                    "content": result_str
                })

        return state
