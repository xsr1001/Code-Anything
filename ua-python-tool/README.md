# UA Python Tool

轻量级代码图谱生成和 LLM 上下文构建工具 - Python 版本

## 功能特性

- 📊 **图谱加载**: 从 JSON 文件加载知识图谱
- 🔍 **模糊搜索**: 基于 fuzzywuzzy 的节点搜索
- 🧠 **上下文构建**: 为 LLM 构建结构化的图谱上下文
- 📝 **Markdown 格式化**: 将图谱转换为 LLM 友好的 Markdown 格式

## 安装

```bash
pip install ua-tool
```

或开发模式：

```bash
pip install -e .
```

## 快速开始

### 1. 加载图谱

```python
from ua_tool import load_graph

# 加载图谱文件
graph = load_graph("/path/to/knowledge-graph.json")
```

### 2. 搜索节点

```python
from ua_tool import search_nodes, SearchEngine

# 方法一：使用便捷函数
results = search_nodes(graph, "auth controller", limit=10)

# 方法二：使用搜索引擎
engine = SearchEngine(graph["nodes"])
results = engine.search("user service", types=["function", "class"], limit=5)

for result in results:
    print(f"Node: {result['nodeId']}, Score: {result['score']}")
```

### 3. 构建 LLM 上下文

```python
from ua_tool import build_chat_context, format_context_for_prompt

# 构建上下文
context = build_chat_context(graph, "如何添加新的 API 端点？")

# 格式化为 Markdown
markdown_context = format_context_for_prompt(context)
print(markdown_context)
```

### 4. 完整示例

```python
from ua_tool import load_graph, build_chat_context, format_context_for_prompt

# 加载图谱
graph = load_graph("./output/knowledge-graph.json")

# 用户查询
query = "如何实现用户认证功能？"

# 构建并格式化上下文
context = build_chat_context(graph, query)
prompt_context = format_context_for_prompt(context)

# 构建完整的 LLM 提示词
system_instruction = """
You are a knowledgeable assistant that answers questions about a software codebase.
Use the following knowledge graph context to inform your answer.
Reference specific files, functions, classes, and relationships from the graph.
Be concise but thorough — link concepts to actual code locations.
"""

full_prompt = f"{system_instruction}\n\n---\n\n{prompt_context}\n---\n\n**User question:** {query}"

# 发送给 LLM
# response = llm.chat(full_prompt)
```

## 输出示例

生成的 Markdown 上下文格式：

```markdown
# Project: My Application

一个现代化的 Web 应用程序...

**Languages:** TypeScript, Python
**Frameworks:** React, Express

## Relevant Layers

### API Layer
HTTP endpoints, route handlers, and API controllers

## Code Components

### AuthService (class)
- **File:** src/services/auth.service.ts
- **Complexity:** moderate
- **Summary:** 处理用户认证和令牌管理
- **Tags:** auth, security, jwt

## Relationships

- UserController --[calls]--> AuthService: 调用认证服务
- AuthService --[depends_on]--> TokenService: 依赖令牌服务
```

## API 参考

### 核心函数

#### `load_graph(path: str | Path) -> KnowledgeGraph`
从 JSON 文件加载知识图谱。

#### `save_graph(graph: KnowledgeGraph, path: str | Path) -> None`
将知识图谱保存为 JSON 文件。

#### `search_nodes(graph, query, types=None, limit=50) -> list[SearchResult]`
便捷搜索函数。

#### `build_chat_context(graph, query, max_nodes=15) -> ChatContext`
构建聊天上下文，包括相关节点、边和层。

#### `format_context_for_prompt(context: ChatContext) -> str`
将上下文格式化为 Markdown 字符串。

### 类

#### `SearchEngine`
- `__init__(nodes: list[GraphNode])`
- `search(query, types=None, limit=50) -> list[SearchResult]`
- `get_node(node_id: str) -> GraphNode | None`

## 依赖

- Python >= 3.10
- fuzzywuzzy >= 0.18.0
- python-Levenshtein >= 0.23.0

## License

MIT
