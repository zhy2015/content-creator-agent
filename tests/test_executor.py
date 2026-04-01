import os
import tempfile
from pathlib import Path
from core.models import ActionIntent
from runtime.sandbox.local_sandbox import LocalSandbox
from runtime.executor import ActionExecutor

def test_executor_with_local_sandbox():
    # 创建一个临时目录作为沙箱环境
    with tempfile.TemporaryDirectory() as temp_dir:
        # 配置沙箱，将虚拟路径 /workspace 映射到真实的 temp_dir
        sandbox = LocalSandbox(
            id="test-sandbox",
            path_mappings={"/workspace": temp_dir}
        )
        executor = ActionExecutor(sandbox)

        # 1. 测试文件写入 (写入到沙箱内的虚拟路径)
        write_intent = ActionIntent(
            action_name="file.write",
            parameters={
                "path": "/workspace/hello.txt",
                "content": "Hello, Hidream Creator!"
            }
        )
        write_result = executor.execute(write_intent)
        assert write_result["success"] is True

        # 验证真实文件是否在临时目录生成
        real_file_path = Path(temp_dir) / "hello.txt"
        assert real_file_path.exists()
        assert real_file_path.read_text() == "Hello, Hidream Creator!"

        # 2. 测试文件读取
        read_intent = ActionIntent(
            action_name="file.read",
            parameters={"path": "/workspace/hello.txt"}
        )
        read_result = executor.execute(read_intent)
        assert read_result["success"] is True
        assert read_result["content"] == "Hello, Hidream Creator!"

        # 3. 测试命令执行 (列出虚拟目录下的文件)
        bash_intent = ActionIntent(
            action_name="bash.execute",
            parameters={"command": "ls -l /workspace"}
        )
        bash_result = executor.execute(bash_intent)
        assert bash_result["success"] is True
        assert "hello.txt" in bash_result["output"]

        # 4. 测试 list_dir
        list_intent = ActionIntent(
            action_name="file.list",
            parameters={"path": "/workspace"}
        )
        list_result = executor.execute(list_intent)
        assert list_result["success"] is True
        # 返回的结果应该是映射回虚拟路径的形式
        assert any("/workspace/hello.txt" in entry for entry in list_result["entries"])
