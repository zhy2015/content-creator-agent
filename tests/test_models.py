import json
from core.models import AgentState, ActionSchema, DeliveryContext, ActionIntent

def test_agent_state_serialization():
    # 构造一个 Mock 的 Action
    read_action = ActionSchema(
        name="file.read",
        description="Read a local file",
        permissions=["fs:read"],
        inputs={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"]
        },
        outputs={
            "type": "object",
            "properties": {"content": {"type": "string"}}
        },
        runtime_type="local"
    )

    # 构造一个完整的 State
    state = AgentState(
        session_id="session-123",
        delivery_context=DeliveryContext(channel="cli", user_id="admin"),
        history=[
            {"role": "user", "content": "帮我读取 README.md"}
        ],
        available_actions=[read_action],
        next_intent=ActionIntent(
            action_name="file.read",
            parameters={"path": "README.md"}
        )
    )

    # 测试序列化
    state_json = state.model_dump_json()
    assert isinstance(state_json, str)
    
    # 测试反序列化
    parsed_state = AgentState.model_validate_json(state_json)
    assert parsed_state.session_id == "session-123"
    assert parsed_state.delivery_context.channel == "cli"
    assert len(parsed_state.available_actions) == 1
    assert parsed_state.next_intent is not None
    assert parsed_state.next_intent.action_name == "file.read"

def test_action_schema_validation():
    # 测试缺少必填字段时的报错 (Pydantic 自带能力)
    try:
        ActionSchema(name="invalid") # 缺少 description 和 inputs
        assert False, "Should raise ValidationError"
    except Exception as e:
        assert "validation error" in str(e).lower()
