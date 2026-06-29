#!/usr/bin/env python3
"""
使用示例：演示如何使用 ua_tool 构建 LLM 上下文
"""

from ua_tool import (
    load_graph,
    save_graph,
    search_nodes,
    build_chat_context,
    format_context_for_prompt,
    SearchEngine,
)

# 示例图谱数据（实际使用时从文件加载）
SAMPLE_GRAPH = {
    "version": "1.0.0",
    "kind": "codebase",
    "project": {
        "name": "示例项目",
        "languages": ["TypeScript", "Python"],
        "frameworks": ["React", "Express"],
        "description": "一个现代化的全栈 Web 应用程序",
        "analyzedAt": "2024-01-15T10:00:00Z",
        "gitCommitHash": "abc123"
    },
    "nodes": [
        {
            "id": "file:src/auth/auth.service.ts",
            "type": "file",
            "name": "auth.service.ts",
            "filePath": "src/auth/auth.service.ts",
            "summary": "处理用户认证和令牌管理",
            "tags": ["auth", "security", "jwt"],
            "complexity": "moderate"
        },
        {
            "id": "class:AuthService",
            "type": "class",
            "name": "AuthService",
            "filePath": "src/auth/auth.service.ts",
            "summary": "认证服务类，提供登录、登出和令牌验证功能",
            "tags": ["auth", "service"],
            "complexity": "moderate"
        },
        {
            "id": "function:login",
            "type": "function",
            "name": "login",
            "filePath": "src/auth/auth.service.ts",
            "summary": "用户登录函数，验证凭据并返回 JWT",
            "tags": ["auth", "login"],
            "complexity": "simple"
        },
        {
            "id": "file:src/api/user.controller.ts",
            "type": "file",
            "name": "user.controller.ts",
            "filePath": "src/api/user.controller.ts",
            "summary": "用户相关的 API 控制器",
            "tags": ["api", "controller", "users"],
            "complexity": "moderate"
        },
        {
            "id": "class:UserController",
            "type": "class",
            "name": "UserController",
            "filePath": "src/api/user.controller.ts",
            "summary": "处理用户 CRUD 操作的控制器",
            "tags": ["api", "controller"],
            "complexity": "moderate"
        }
    ],
    "edges": [
        {
            "source": "class:UserController",
            "target": "class:AuthService",
            "type": "calls",
            "direction": "forward",
            "description": "调用认证服务进行用户验证",
            "weight": 0.9
        },
        {
            "source": "function:login",
            "target": "class:AuthService",
            "type": "contains",
            "direction": "backward",
            "weight": 1.0
        }
    ],
    "layers": [
        {
            "id": "layer:api-layer",
            "name": "API Layer",
            "description": "HTTP endpoints and controllers",
            "nodeIds": ["file:src/api/user.controller.ts", "class:UserController"]
        },
        {
            "id": "layer:service-layer",
            "name": "Service Layer",
            "description": "Business logic and services",
            "nodeIds": ["file:src/auth/auth.service.ts", "class:AuthService", "function:login"]
        }
    ],
    "tour": []
}


def main():
    print("=" * 60)
    print("UA Python Tool 使用示例")
    print("=" * 60)
    
    # 1. 保存示例图谱到文件
    print("\n1. 保存示例图谱...")
    save_graph(SAMPLE_GRAPH, "./example-graph.json")
    print("   ✓ 图谱已保存到 ./example-graph.json")
    
    # 2. 从文件加载图谱
    print("\n2. 从文件加载图谱...")
    graph = load_graph("./example-graph.json")
    print(f"   ✓ 加载成功：{graph['project']['name']}")
    print(f"     - 节点数：{len(graph['nodes'])}")
    print(f"     - 边数：{len(graph['edges'])}")
    print(f"     - 层数：{len(graph['layers'])}")
    
    # 3. 搜索节点
    print("\n3. 搜索节点 'auth'...")
    results = search_nodes(graph, "auth", limit=5)
    for r in results:
        node_id = r["nodeId"]
        score = r["score"]
        print(f"   - {node_id} (匹配度：{1-score:.2%})")
    
    # 4. 使用搜索引擎进行高级搜索
    print("\n4. 使用搜索引擎搜索 'controller' (仅限 class 类型)...")
    engine = SearchEngine(graph["nodes"])
    results = engine.search("controller", types=["class"], limit=3)
    for r in results:
        node = engine.get_node(r["nodeId"])
        if node:
            print(f"   - {node['name']} ({node['type']})")
    
    # 5. 构建 LLM 上下文
    print("\n5. 构建 LLM 上下文...")
    query = "如何实现用户认证功能？"
    context = build_chat_context(graph, query)
    
    print(f"   ✓ 上下文构建完成:")
    print(f"     - 相关节点：{len(context['relevantNodes'])}")
    print(f"     - 相关边：{len(context['relevantEdges'])}")
    print(f"     - 相关层：{len(context['relevantLayers'])}")
    
    # 6. 格式化为 Markdown
    print("\n6. 格式化上下文为 Markdown:")
    print("-" * 60)
    markdown = format_context_for_prompt(context)
    print(markdown)
    print("-" * 60)
    
    # 7. 构建完整的 LLM 提示词
    print("\n7. 完整的 LLM 提示词示例:")
    system_instruction = """You are a knowledgeable assistant that answers questions about a software codebase.
Use the following knowledge graph context to inform your answer.
Reference specific files, functions, classes, and relationships from the graph."""
    
    full_prompt = f"{system_instruction}\n\n---\n\n{markdown}\n---\n\n**User question:** {query}"
    print(f"\n提示词长度：{len(full_prompt)} 字符")
    print("\n前 500 字符预览:")
    print(full_prompt[:500] + "...")
    
    print("\n" + "=" * 60)
    print("示例执行完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
