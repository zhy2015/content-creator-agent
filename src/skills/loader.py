import os
import yaml
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from pathlib import Path

class SkillManifest(BaseModel):
    """
    Skill 的元数据定义 (通常从 skill.yaml 或 SKILL.md 的 frontmatter 中加载)
    借鉴了 OpenClaw 和 Claude-Code 的声明式理念
    """
    name: str = Field(..., description="技能名称，如 'video-frames'")
    description: str = Field(..., description="一句话描述，用于向用户展示")
    version: str = Field(default="1.0.0")
    required_actions: List[str] = Field(default_factory=list, description="该技能依赖的底层 Action 列表")
    instructions: str = Field(..., description="核心 Prompt / SOP，将被注入到大模型的 System Prompt 中")

class SkillLoader:
    """
    负责从文件系统中加载 Skills。
    我们采用最简单的结构：每个 Skill 是一个目录，里面包含一个 skill.yaml (元数据) 和 instructions.md (Prompt)。
    """
    def __init__(self, skills_dir: str):
        self.skills_dir = Path(skills_dir)
        self.loaded_skills: Dict[str, SkillManifest] = {}

    def load_all(self) -> None:
        """扫描目录并加载所有合法的 Skills"""
        if not self.skills_dir.exists():
            return

        for entry in self.skills_dir.iterdir():
            if entry.is_dir():
                self._load_single_skill(entry)

    def _load_single_skill(self, skill_path: Path) -> None:
        yaml_path = skill_path / "skill.yaml"
        prompt_path = skill_path / "instructions.md"

        if not yaml_path.exists() or not prompt_path.exists():
            return  # 缺少必要文件，跳过

        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                metadata = yaml.safe_load(f)
            
            with open(prompt_path, "r", encoding="utf-8") as f:
                instructions = f.read()

            manifest = SkillManifest(
                name=metadata.get("name", skill_path.name),
                description=metadata.get("description", ""),
                version=metadata.get("version", "1.0.0"),
                required_actions=metadata.get("required_actions", []),
                instructions=instructions
            )
            self.loaded_skills[manifest.name] = manifest
        except Exception as e:
            print(f"Warning: Failed to load skill at {skill_path}: {e}")

    def get_skill(self, name: str) -> Optional[SkillManifest]:
        return self.loaded_skills.get(name)

    def get_all_instructions(self) -> str:
        """将所有已加载的 Skill 指令拼接起来（如果 Agent 一次性挂载多个技能）"""
        parts = []
        for skill in self.loaded_skills.values():
            parts.append(f"=== SKILL: {skill.name} ===\n{skill.instructions}\n")
        return "\n".join(parts)
