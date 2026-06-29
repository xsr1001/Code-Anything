"""
图谱加载和保存功能
"""

import json
from pathlib import Path
from .types import KnowledgeGraph


def load_graph(graph_path: str | Path) -> KnowledgeGraph:
    """
    从 JSON 文件加载知识图谱
    
    Args:
        graph_path: 图谱 JSON 文件路径
        
    Returns:
        KnowledgeGraph 对象
        
    Raises:
        FileNotFoundError: 文件不存在
        json.JSONDecodeError: JSON 格式错误
    """
    path = Path(graph_path)
    if not path.exists():
        raise FileNotFoundError(f"图谱文件不存在：{path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data


def save_graph(graph: KnowledgeGraph, output_path: str | Path, indent: int = 2) -> None:
    """
    将知识图谱保存为 JSON 文件
    
    Args:
        graph: 知识图谱对象
        output_path: 输出文件路径
        indent: JSON 缩进空格数，默认 2
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(graph, f, ensure_ascii=False, indent=indent)
