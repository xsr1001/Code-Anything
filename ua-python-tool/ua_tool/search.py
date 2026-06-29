"""
搜索引擎 - 基于 fuzzywuzzy 的模糊搜索
对应 TypeScript 的 search.ts (使用 Fuse.js)
"""

from typing import NotRequired, TypedDict
from .types import GraphNode, NodeType

try:
    from fuzzywuzzy import fuzz, process
except ImportError:
    raise ImportError(
        "需要安装 fuzzywuzzy: pip install fuzzywuzzy python-Levenshtein"
    )


class SearchResult(TypedDict):
    """搜索结果"""
    nodeId: str
    score: float  # 0 = 完美匹配，100 = 最差匹配


class SearchOptions(TypedDict, total=False):
    """搜索选项"""
    types: list[NodeType]
    limit: int


# 搜索权重配置
SEARCH_KEYS = [
    ("name", 0.4),
    ("tags", 0.3),
    ("summary", 0.2),
    ("languageNotes", 0.1),
]


class SearchEngine:
    """
    图谱搜索引擎
    
    使用模糊匹配搜索节点，支持按类型过滤和结果限制
    """
    
    def __init__(self, nodes: list[GraphNode]):
        """
        初始化搜索引擎
        
        Args:
            nodes: 节点列表
        """
        self.nodes = nodes
        self._node_map = {node["id"]: node for node in nodes}
    
    def search(
        self,
        query: str,
        types: list[NodeType] | None = None,
        limit: int = 50
    ) -> list[SearchResult]:
        """
        搜索节点
        
        Args:
            query: 搜索查询字符串
            types: 可选的节点类型过滤列表
            limit: 返回结果数量限制
            
        Returns:
            搜索结果列表，按匹配度排序
        """
        query = query.strip()
        if not query:
            return []
        
        # 按类型过滤节点
        candidates = self.nodes
        if types:
            candidates = [n for n in candidates if n["type"] in types]
        
        if not candidates:
            return []
        
        # 为每个搜索键创建选择器
        def extract_search_text(node: GraphNode) -> str:
            """提取节点的搜索文本"""
            parts = []
            for key, _ in SEARCH_KEYS:
                value = node.get(key)
                if value:
                    if isinstance(value, list):
                        parts.append(" ".join(str(v) for v in value))
                    else:
                        parts.append(str(value))
            return " ".join(parts)
        
        # 创建搜索列表
        search_list = [(extract_search_text(n), n["id"]) for n in candidates]
        
        # 使用 process.extract 进行模糊搜索
        # ratio 方法返回 0-100 的分数，100 表示完全匹配
        raw_results = process.extract(
            query,
            search_list,
            limit=limit,
            scorer=fuzz.WRatio  # 使用加权比率
        )
        
        # 转换结果格式
        results: list[SearchResult] = []
        for item in raw_results:
            # fuzzywuzzy 返回 (text, score) 或 (text, score, additional) 格式
            if len(item) == 2:
                text, score = item
                node_id = text[1] if isinstance(text, tuple) else text
            else:
                text, node_id, score = item
            
            # 将分数转换为 0-1 范围 (fuzzywuzzy 是 0-100，越高越好)
            # 我们需要反转：0=完美匹配，1=最差匹配
            normalized_score = (100 - score) / 100.0
            results.append({
                "nodeId": node_id,
                "score": normalized_score
            })
        
        return results
    
    def get_node(self, node_id: str) -> GraphNode | None:
        """
        根据 ID 获取节点
        
        Args:
            node_id: 节点 ID
            
        Returns:
            节点对象，不存在则返回 None
        """
        return self._node_map.get(node_id)
