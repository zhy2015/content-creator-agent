from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

class ActionSchema(BaseModel):
    """
    统一的 Action 定义契约 (对应 agent.yml 中的 actions)
    不再区分 Tool / Skill / Subagent，统一为带有明确输入输出的 Action。
    """
    name: str = Field(..., description="Action 的唯一名称")
    version: str = Field(default="1.0.0")
    description: str = Field(..., description="Action 的功能描述，用于 LLM 理解")
    permissions: List[str] = Field(default_factory=list, description="执行该 Action 需要的权限列表")
    inputs: Dict[str, Any] = Field(..., description="输入的 JSON Schema 定义")
    outputs: Dict[str, Any] = Field(default_factory=dict, description="输出的 JSON Schema 定义")
    side_effects: bool = Field(default=False, description="是否具有副作用（写文件、调用外部 API 等）")
    runtime_type: Literal["local", "gateway"] = Field(default="local", description="执行环境")
    endpoint: Optional[str] = Field(default=None, description="如果是 gateway 运行时，对应的远程端点")

class DeliveryContext(BaseModel):
    """记录用户触点（CLI/Web/IM），用于路由审批流和消息"""
    channel: str = Field(default="cli", description="触达渠道，如 cli, wechat, web")
    user_id: str = Field(default="system", description="当前操作的用户 ID")

class ActionIntent(BaseModel):
    """Agent 决定执行的下一个动作"""
    action_name: str = Field(..., description="要执行的 Action 名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Action 的输入参数")

class AgentState(BaseModel):
    """
    Agent 的核心状态机模型。
    这是一个纯数据结构，支持完全的序列化和反序列化。
    """
    session_id: str = Field(..., description="当前会话的唯一标识")
    parent_session_id: Optional[str] = Field(default=None, description="用于追踪 Subagent 血缘")
    delivery_context: DeliveryContext = Field(default_factory=DeliveryContext)
    history: List[Dict[str, Any]] = Field(default_factory=list, description="对话与事件的历史上下文 (Transcript-centric)")
    scratchpad: Dict[str, Any] = Field(default_factory=dict, description="短期记忆 / 规划草稿")
    skill_snapshot: List[str] = Field(default_factory=list, description="Session 启动时锁定的技能快照，保证执行期间环境稳定")
    available_actions: List[ActionSchema] = Field(default_factory=list, description="当前可用的 Action 列表")
    next_intent: Optional[ActionIntent] = Field(default=None, description="核心引擎产出的下一个意图")
