import os
import sys
import uuid
from dotenv import load_dotenv

# 确保能找到 src 目录
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "src")))

from core.models import AgentState, ActionSchema, DeliveryContext
from core.main_agent import MainAgent
from runtime.executor import ActionExecutor
from runtime.sandbox.local_sandbox import LocalSandbox
from skills.loader import SkillLoader

def load_default_actions() -> list[ActionSchema]:
    return [
        ActionSchema(
            name="file.write",
            description="Write content to a file",
            inputs={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "absolute path in workspace"},
                    "content": {"type": "string"}
                },
                "required": ["path", "content"]
            }
        ),
        ActionSchema(
            name="file.read",
            description="Read content from a file",
            inputs={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "absolute path in workspace"}
                },
                "required": ["path"]
            }
        ),
        ActionSchema(
            name="bash.execute",
            description="Execute a bash command in the workspace",
            inputs={
                "type": "object",
                "properties": {
                    "command": {"type": "string"}
                },
                "required": ["command"]
            }
        )
    ]

def main():
    # 1. 加载环境变量 (优先加载 .env)
    load_dotenv()
    
    # 获取模型配置
    model_name = os.getenv("AGENT_MODEL", "gpt-4o-mini")
    
    # LiteLLM 只需要 OPENAI_API_KEY 和 OPENAI_API_BASE 就可以支持任何 OpenAI 兼容的端点
    if not os.getenv("OPENAI_API_KEY"):
        print("\033[91mError: OPENAI_API_KEY is not set in environment or .env file.\033[0m")
        sys.exit(1)

    # 2. 初始化环境
    workspace_dir = os.path.abspath("./workspace")
    os.makedirs(workspace_dir, exist_ok=True)
    
    sandbox = LocalSandbox(
        id="cli-sandbox",
        path_mappings={"/workspace": workspace_dir}
    )
    executor = ActionExecutor(sandbox)

    # 3. 加载 Skills 和 Actions
    actions = load_default_actions()
    
    loader = SkillLoader("./skills")
    loader.load_all()
    skill_snapshot = [skill.instructions for skill in loader.loaded_skills.values()]

    # 4. 初始化状态和 Agent
    state = AgentState(
        session_id=str(uuid.uuid4()),
        delivery_context=DeliveryContext(channel="cli"),
        history=[],
        skill_snapshot=skill_snapshot,
        available_actions=actions
    )
    
    agent = MainAgent(model_name=model_name, executor=executor)

    print("\033[92m=== Hidream Creator OS ===\033[0m")
    print(f"Model: {model_name}")
    print(f"Workspace: {workspace_dir}")
    print(f"Loaded Skills: {len(loader.loaded_skills)}")
    print("Type 'exit' or 'quit' to stop.\n")

    # 5. REPL 循环
    while True:
        try:
            user_input = input("\033[94m> \033[0m").strip()
            if not user_input:
                continue
            if user_input.lower() in ['exit', 'quit']:
                break
                
            # 将用户输入加入历史
            state.history.append({"role": "user", "content": user_input})
            
            # Agent Loop (处理多轮 Tool Call)
            while True:
                state = agent.step(state)
                
                # 如果最后一条消息是 assistant 且没有 tool_calls (说明是最终回复)，则跳出内层循环
                last_msg = state.history[-1]
                if last_msg.get("role") == "assistant" and not last_msg.get("tool_calls"):
                    break
                    
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\n\033[91mError: {str(e)}\033[0m")

if __name__ == "__main__":
    main()
