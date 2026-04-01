from typing import Any, Dict
from core.models import ActionIntent
from runtime.sandbox.local_sandbox import LocalSandbox

class ActionExecutor:
    """
    负责执行 ActionIntent 的运行时。
    将核心引擎产出的意图，通过 Sandbox 转换为真实的文件操作或命令执行。
    """
    def __init__(self, sandbox: LocalSandbox):
        self.sandbox = sandbox

    def execute(self, intent: ActionIntent) -> Dict[str, Any]:
        """执行一个 Action，并返回结果"""
        action_name = intent.action_name
        params = intent.parameters

        try:
            if action_name == "file.read":
                path = params.get("path")
                if not path:
                    raise ValueError("Missing 'path' parameter")
                content = self.sandbox.read_file(path)
                return {"success": True, "content": content}

            elif action_name == "file.write":
                path = params.get("path")
                content = params.get("content")
                if not path or content is None:
                    raise ValueError("Missing 'path' or 'content' parameter")
                self.sandbox.write_file(path, content)
                return {"success": True, "message": f"Successfully wrote to {path}"}

            elif action_name == "bash.execute":
                command = params.get("command")
                if not command:
                    raise ValueError("Missing 'command' parameter")
                output = self.sandbox.execute_command(command)
                return {"success": True, "output": output}
            
            elif action_name == "file.list":
                path = params.get("path", ".")
                entries = self.sandbox.list_dir(path)
                return {"success": True, "entries": entries}

            else:
                return {"success": False, "error": f"Unknown action: {action_name}"}

        except Exception as e:
            return {"success": False, "error": str(e)}
