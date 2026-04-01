import os
from core.models import AgentState, ActionSchema, DeliveryContext
from core.main_agent import MainAgent
from runtime.executor import ActionExecutor
from runtime.sandbox.local_sandbox import LocalSandbox
from skills.loader import SkillLoader

# 1. 准备沙箱和执行器
sandbox = LocalSandbox(
    id="demo-sandbox",
    path_mappings={"/workspace": os.path.abspath("./workspace")}
)
os.makedirs("./workspace", exist_ok=True)
executor = ActionExecutor(sandbox)

# 2. 定义可用的 Actions (应该从 agent.yml 加载，这里硬编码演示)
actions = [
    ActionSchema(
        name="file.write",
        description="Write content to a file",
        inputs={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "absolute path"},
                "content": {"type": "string"}
            },
            "required": ["path", "content"]
        }
    )
]

# 3. 加载 Skill
loader = SkillLoader("./skills")
loader.load_all()
content_writer_skill = loader.get_skill("content_writer")

skill_snapshot = []
if content_writer_skill:
    print(f"Loaded Skill: {content_writer_skill.name}")
    skill_snapshot.append(content_writer_skill.instructions)

# 4. 初始化 State
state = AgentState(
    session_id="demo-1",
    delivery_context=DeliveryContext(channel="cli"),
    history=[
        {"role": "user", "content": "帮我写一个介绍人工智能的推文草稿，存到 /workspace/ai_tweet.md"}
    ],
    skill_snapshot=skill_snapshot,
    available_actions=actions
)

# 5. 初始化大脑并运行
# 这里用一个便宜且速度快的模型做演示 (你需要配置 OPENAI_API_KEY 或替换成你想用的提供商)
# 例如: export OPENAI_API_KEY="sk-xxx" 
# 或者换成 qwen/deepseek (litellm 支持)
agent = MainAgent(model_name="gpt-4o-mini", executor=executor)

print("\n--- Starting Agent Loop ---")
# 跑两轮：第一轮思考调用工具，第二轮根据工具结果输出最终回复
state = agent.step(state)
if state.history[-1].get("role") == "tool":
    state = agent.step(state)

print("\n--- Done ---")
print(f"Check the file at: ./workspace/ai_tweet.md")
