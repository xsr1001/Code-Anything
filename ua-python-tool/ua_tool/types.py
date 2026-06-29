"""
类型定义 - 对应 TypeScript 的 types.ts
"""

from typing import TypedDict, Literal, NotRequired

# Node types (21 total: 5 code + 8 non-code + 3 domain + 5 knowledge)
NodeType = Literal[
    "file", "function", "class", "module", "concept",
    "config", "document", "service", "table", "endpoint",
    "pipeline", "schema", "resource",
    "domain", "flow", "step",
    "article", "entity", "topic", "claim", "source"
]

# Edge types (35 total in 8 categories)
EdgeType = Literal[
    "imports", "exports", "contains", "inherits", "implements",  # Structural
    "calls", "subscribes", "publishes", "middleware",              # Behavioral
    "reads_from", "writes_to", "transforms", "validates",         # Data flow
    "depends_on", "tested_by", "configures",                       # Dependencies
    "related", "similar_to",                                         # Semantic
    "deploys", "serves", "provisions", "triggers",                # Infrastructure
    "migrates", "documents", "routes", "defines_schema",          # Schema/Data
    "contains_flow", "flow_step", "cross_domain",                  # Domain
    "cites", "contradicts", "builds_on", "exemplifies", "categorized_under", "authored_by"  # Knowledge
]


class KnowledgeMeta(TypedDict, total=False):
    """知识元数据"""
    wikilinks: list[str]
    backlinks: list[str]
    category: str
    content: str


class DomainMeta(TypedDict, total=False):
    """领域元数据"""
    entities: list[str]
    businessRules: list[str]
    crossDomainInteractions: list[str]
    entryPoint: str
    entryType: Literal["http", "cli", "event", "cron", "manual"]


class GraphNode(TypedDict):
    """图谱节点"""
    id: str
    type: NodeType
    name: str
    filePath: NotRequired[str]
    lineRange: NotRequired[tuple[int, int]]
    summary: str
    tags: list[str]
    complexity: Literal["simple", "moderate", "complex"]
    languageNotes: NotRequired[str]
    domainMeta: NotRequired[DomainMeta]
    knowledgeMeta: NotRequired[KnowledgeMeta]


class GraphEdge(TypedDict):
    """图谱边"""
    source: str
    target: str
    type: EdgeType
    direction: Literal["forward", "backward", "bidirectional"]
    description: NotRequired[str]
    weight: float  # 0-1


class Layer(TypedDict):
    """逻辑层"""
    id: str
    name: str
    description: str
    nodeIds: list[str]


class TourStep(TypedDict, total=False):
    """导览步骤"""
    order: int
    title: str
    description: str
    nodeIds: list[str]
    languageLesson: str


class ProjectMeta(TypedDict):
    """项目元数据"""
    name: str
    languages: list[str]
    frameworks: list[str]
    description: str
    analyzedAt: str
    gitCommitHash: str


class KnowledgeGraph(TypedDict):
    """知识图谱根结构"""
    version: str
    kind: NotRequired[Literal["codebase", "knowledge"]]
    project: ProjectMeta
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    layers: list[Layer]
    tour: list[TourStep]
