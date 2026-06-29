"""
UA Python Tool - 轻量级代码图谱生成和LLM上下文构建工具

用法:
    from ua_tool import load_graph, build_context, search_nodes
    
    # 加载图谱
    graph = load_graph("/path/to/graph.json")
    
    # 搜索节点
    results = search_nodes(graph, "auth controller", limit=10)
    
    # 构建LLM上下文
    context = build_context(graph, "如何添加新的API端点？")
    print(context)
"""

from .loader import load_graph, save_graph
from .search import SearchEngine, SearchResult
from .context_builder import build_chat_context, format_context_for_prompt, ChatContext
from .types import (
    KnowledgeGraph,
    GraphNode,
    GraphEdge,
    Layer,
    ProjectMeta,
    NodeType,
    EdgeType,
)

__version__ = "0.1.0"
__all__ = [
    # 核心功能
    "load_graph",
    "save_graph",
    "build_chat_context",
    "format_context_for_prompt",
    "SearchEngine",
    "search_nodes",
    
    # 类型
    "KnowledgeGraph",
    "GraphNode",
    "GraphEdge",
    "Layer",
    "ProjectMeta",
    "ChatContext",
    "SearchResult",
    "NodeType",
    "EdgeType",
]


def search_nodes(
    graph: KnowledgeGraph,
    query: str,
    types: list[NodeType] | None = None,
    limit: int = 50
) -> list[SearchResult]:
    """
    便捷函数：在图谱中搜索节点
    
    Args:
        graph: 知识图谱 (dict 或 KnowledgeGraph)
        query: 搜索查询
        types: 可选的节点类型过滤
        limit: 返回结果数量限制
    
    Returns:
        搜索结果列表
    """
    # 支持 dict 和 TypedDict
    nodes = graph["nodes"] if isinstance(graph, dict) else graph.nodes
    engine = SearchEngine(nodes)
    return engine.search(query, types=types, limit=limit)
