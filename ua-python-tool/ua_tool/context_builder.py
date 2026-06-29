"""
上下文构建器 - 构建 LLM 可用的图谱上下文
对应 TypeScript 的 context-builder.ts
"""

from typing import TypedDict
from .types import KnowledgeGraph, GraphNode, GraphEdge, Layer


class ChatContext(TypedDict):
    """聊天上下文"""
    projectName: str
    projectDescription: str
    languages: list[str]
    frameworks: list[str]
    relevantNodes: list[GraphNode]
    relevantEdges: list[GraphEdge]
    relevantLayers: list[Layer]
    query: str


def build_chat_context(
    graph: KnowledgeGraph,
    query: str,
    max_nodes: int = 15
) -> ChatContext:
    """
    从知识图谱构建聊天上下文
    
    通过搜索与查询相关的节点，扩展 1 跳关系，并收集相关层
    
    Args:
        graph: 知识图谱
        query: 用户查询
        max_nodes: 最大节点数量限制
        
    Returns:
        ChatContext 对象
    """
    # 延迟导入避免循环依赖
    from .search import SearchEngine
    
    limit = max_nodes
    
    # 1. 使用搜索引擎查找相关节点
    engine = SearchEngine(graph["nodes"])
    search_results = engine.search(query, limit=limit)
    
    # 构建匹配节点 ID 集合
    matched_ids = {r["nodeId"] for r in search_results}
    
    # 2. 扩展到连接节点 (通过边 1 跳)
    expanded_ids = set(matched_ids)
    for edge in graph["edges"]:
        if edge["source"] in matched_ids:
            expanded_ids.add(edge["target"])
        if edge["target"] in matched_ids:
            expanded_ids.add(edge["source"])
    
    # 收集实际的节点对象
    node_map = {n["id"]: n for n in graph["nodes"]}
    relevant_nodes: list[GraphNode] = []
    for node_id in expanded_ids:
        node = node_map.get(node_id)
        if node:
            relevant_nodes.append(node)
    
    # 3. 收集两端都在相关集合中的边
    relevant_edges = [
        e for e in graph["edges"]
        if e["source"] in expanded_ids and e["target"] in expanded_ids
    ]
    
    # 4. 查找包含任何相关节点的层
    relevant_layers = [
        layer for layer in graph["layers"]
        if any(node_id in expanded_ids for node_id in layer["nodeIds"])
    ]
    
    return {
        "projectName": graph["project"]["name"],
        "projectDescription": graph["project"]["description"],
        "languages": graph["project"]["languages"],
        "frameworks": graph["project"]["frameworks"],
        "relevantNodes": relevant_nodes,
        "relevantEdges": relevant_edges,
        "relevantLayers": relevant_layers,
        "query": query,
    }


def format_context_for_prompt(context: ChatContext) -> str:
    """
    将 ChatContext 格式化为可读的 Markdown 字符串供 LLM 使用
    
    Args:
        context: 聊天上下文
        
    Returns:
        Markdown 格式的上下文字符串
    """
    lines: list[str] = []
    
    # 项目头部
    lines.append(f"# Project: {context['projectName']}")
    lines.append("")
    lines.append(context["projectDescription"])
    lines.append("")
    lines.append(f"**Languages:** {', '.join(context['languages'])}")
    lines.append(f"**Frameworks:** {', '.join(context['frameworks'])}")
    lines.append("")
    
    # 层部分
    if context["relevantLayers"]:
        lines.append("## Relevant Layers")
        lines.append("")
        for layer in context["relevantLayers"]:
            lines.append(f"### {layer['name']}")
            lines.append(layer["description"])
            lines.append("")
    
    # 节点部分
    if context["relevantNodes"]:
        lines.append("## Code Components")
        lines.append("")
        for node in context["relevantNodes"]:
            lines.append(f"### {node['name']} ({node['type']})")
            if node.get("filePath"):
                lines.append(f"- **File:** {node['filePath']}")
            lines.append(f"- **Complexity:** {node['complexity']}")
            lines.append(f"- **Summary:** {node['summary']}")
            if node.get("tags") and len(node["tags"]) > 0:
                lines.append(f"- **Tags:** {', '.join(node['tags'])}")
            if node.get("languageNotes"):
                lines.append(f"- **Language Notes:** {node['languageNotes']}")
            lines.append("")
    
    # 边/关系部分
    if context["relevantEdges"]:
        node_map = {n["id"]: n for n in context["relevantNodes"]}
        lines.append("## Relationships")
        lines.append("")
        for edge in context["relevantEdges"]:
            source_name = node_map.get(edge["source"], {}).get("name", edge["source"])
            target_name = node_map.get(edge["target"], {}).get("name", edge["target"])
            line = f"- {source_name} --[{edge['type']}]--> {target_name}"
            if edge.get("description"):
                line += f": {edge['description']}"
            lines.append(line)
        lines.append("")
    
    return "\n".join(lines)
