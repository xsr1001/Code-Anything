# 文本转换为知识图谱的过程逻辑和处理细节

本文档详细描述了 Understand-Anything 插件将源代码和配置文件转换为知识图谱的完整流程。

## 一、整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     输入：项目文件                                │
│            (代码文件、配置文件、文档、基础设施文件等)                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 1: 结构提取 (extract-structure.mjs)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ TreeSitter   │  │ 非代码解析器  │  │ 语言提取器    │          │
│  │ Plugin       │  │ (YAML,JSON等)│  │ (Python,TS等)│          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│              │              │               │                    │
│              └──────────────┴───────────────┘                    │
│                          │                                       │
│                          ▼                                       │
│            ┌─────────────────────────┐                           │
│            │ StructuralAnalysis      │                           │
│            │ - functions/classes     │                           │
│            │ - imports/exports       │                           │
│            │ - services/endpoints    │                           │
│            │ - callGraph             │                           │
│            └─────────────────────────┘                           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 2: 语义分析 (file-analyzer agent)                         │
│  - 生成文件/函数/类节点的 summary                                 │
│  - 分配 tags 和 complexity 评级                                  │
│  - 创建语义边 (imports, calls, inherits 等)                       │
│  - 输出 GraphNode[] 和 GraphEdge[]                               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 3: 图谱构建 (GraphBuilder)                                │
│  - 添加节点 (file, function, class, config 等)                    │
│  - 添加边 (contains, imports, calls 等)                          │
│  - 去重处理                                                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  Phase 4: 后处理                                                  │
│  - LayerDetector: 检测架构分层                                    │
│  - TourGenerator: 生成学习导览                                    │
│  - 合并脚本：合并多个批次的图谱                                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     输出：knowledge-graph.json                   │
│  { version, project, nodes[], edges[], layers[], tour[] }        │
└─────────────────────────────────────────────────────────────────┘
```

## 二、Phase 1: 结构提取 (extract-structure.mjs)

### 2.1 核心组件

#### PluginRegistry
统一管理所有分析插件，根据文件路径自动选择合适的解析器。

```typescript
class PluginRegistry {
  private plugins: AnalyzerPlugin[];
  private languageMap: Map<string, AnalyzerPlugin>;
  private languageRegistry: LanguageRegistry;
  
  analyzeFile(filePath: string, content: string): StructuralAnalysis | null;
  extractCallGraph(filePath: string, content: string): CallGraphEntry[] | null;
}
```

#### TreeSitterPlugin
使用 tree-sitter 进行代码语法树解析，支持 10+ 种编程语言。

```typescript
class TreeSitterPlugin implements AnalyzerPlugin {
  // 加载 WASM 语法文件
  async init(): Promise<void>;
  
  // 解析文件返回结构分析结果
  analyzeFile(filePath: string, content: string): StructuralAnalysis;
  
  // 提取函数调用图
  extractCallGraph(filePath: string, content: string): CallGraphEntry[];
}
```

#### LanguageExtractor (语言提取器接口)
每种语言有专门的提取器，将 AST 映射到统一的结构化格式。

```typescript
interface LanguageExtractor {
  languageIds: string[];
  extractStructure(rootNode: TreeSitterNode): StructuralAnalysis;
  extractCallGraph(rootNode: TreeSitterNode): CallGraphEntry[];
}
```

**内置提取器:**
- `PythonExtractor` - Python 代码
- `TypeScriptExtractor` - TypeScript/JavaScript
- `GoExtractor` - Go 语言
- `RustExtractor` - Rust 语言
- `JavaExtractor` - Java/Kotlin
- `RubyExtractor` - Ruby
- `PHPExtractor` - PHP
- `CppExtractor` - C/C++
- `CSharpExtractor` - C#
- `DartExtractor` - Dart

### 2.2 非代码文件解析器

针对配置文件和特殊格式文件的专用解析器:

| 解析器 | 处理文件类型 | 提取内容 |
|--------|-------------|----------|
| `YAMLConfigParser` | .yml, .yaml | 顶层键 (sections) |
| `DockerfileParser` | Dockerfile | services, stages |
| `TerraformParser` | .tf | resources |
| `SQLParser` | .sql | tables, views |
| `GraphQLParser` | .graphql | types, queries, mutations |
| `ProtobufParser` | .proto | messages, services |
| `OpenAPIParser` | openapi.yml | endpoints |
| `MarkdownParser` | .md | sections/headings |
| `JSONParser` | .json | top-level keys |
| `TOMLParser` | .toml | sections |
| `EnvParser` | .env | variables |
| `MakefileParser` | Makefile | targets/steps |
| `ShellParser` | .sh | functions |

### 2.3 输出格式 (StructuralAnalysis)

```typescript
interface StructuralAnalysis {
  // 代码文件
  functions: Array<{
    name: string;
    lineRange: [number, number];
    params: string[];
    returnType?: string;
  }>;
  classes: Array<{
    name: string;
    lineRange: [number, number];
    methods: string[];
    properties: string[];
  }>;
  imports: Array<{
    source: string;
    specifiers: string[];
    lineNumber: number;
  }>;
  exports: Array<{
    name: string;
    lineNumber: number;
    isDefault?: boolean;
  }>;
  
  // 非代码文件
  sections?: SectionInfo[];      // Markdown/YAML章节
  definitions?: DefinitionInfo[]; // GraphQL/Protobuf定义
  services?: ServiceInfo[];       // Docker服务
  endpoints?: EndpointInfo[];     // API端点
  steps?: StepInfo[];             // CI/CD步骤
  resources?: ResourceInfo[];     // Terraform资源
}
```

### 2.4 Python 提取器示例

以 Python 为例展示提取逻辑:

```python
# 遍历 AST 根节点
for node in rootNode.children:
    if node.type == "function_definition":
        # 提取函数名、参数、行号范围
        name = node.childForFieldName("name").text
        params = extractParams(node.childForFieldName("parameters"))
        functions.append({name, lineRange, params})
        
    elif node.type == "class_definition":
        # 提取类名、方法、属性
        name = node.childForFieldName("name").text
        methods = extractMethods(node.body)
        classes.append({name, lineRange, methods, properties})
        
    elif node.type == "import_statement":
        # 提取导入语句
        imports.append({source, specifiers, lineNumber})

# 调用图提取 (DFS遍历)
def walkForCalls(node):
    if node.type == "call":
        callee = findCallee(node)
        entries.append({caller, callee, lineNumber})
    for child in node.children:
        walkForCalls(child)
```

## 三、Phase 2: 语义分析 (file-analyzer Agent)

### 3.1 输入数据

```json
{
  "projectRoot": "/path/to/project",
  "batchFiles": [
    {
      "path": "src/index.ts",
      "language": "typescript",
      "sizeLines": 150,
      "fileCategory": "code"
    }
  ],
  "batchImportData": {
    "src/index.ts": ["./utils", "./config"]
  },
  "neighborMap": {
    "src/index.ts": [
      {"path": "src/utils.ts", "symbols": ["formatDate", "sanitize"]}
    ]
  }
}
```

### 3.2 节点创建规则

#### 文件节点类型映射

| fileCategory | 默认节点类型 | 覆盖条件 |
|-------------|------------|---------|
| `code` | `file` | 标准代码文件 |
| `config` | `config` | 配置文件 |
| `docs` | `document` | 文档文件 |
| `infra` | `service` | Dockerfile, docker-compose |
| `infra` | `pipeline` | CI/CD配置 (.github/workflows) |
| `infra` | `resource` | Terraform, CloudFormation |
| `data` | `table` | SQL表定义 |
| `data` | `schema` | GraphQL, Protobuf |
| `data` | `endpoint` | OpenAPI/Swagger |
| `script` | `file` | Shell脚本 |
| `markup` | `file` | HTML/CSS |

#### 节点 ID 命名规范

```
file:<relative-path>           # 文件节点
function:<path>:<name>         # 函数节点
class:<path>:<name>            # 类节点
config:<relative-path>         # 配置节点
service:<path>:<name>          # 服务节点
endpoint:<path>:<METHOD-path>  # 端点节点
step:<path>:<name>             # 流水线步骤
resource:<path>:<name>         # 基础设施资源
table:<path>:<table-name>      # 数据库表
schema:<path>:<type-name>      # Schema定义
```

### 3.3 语义字段生成

#### Summary (摘要)
- **代码文件**: 描述用途和角色
  - ❌ "utils 文件包含工具函数"
  - ✅ "提供日期格式化和字符串清理辅助函数，被 API 层广泛使用"
  
- **配置文件**: 描述控制内容
  - ✅ "TypeScript 编译器配置，启用严格模式并为 monorepo 设置路径别名"

- **基础设施文件**: 描述部署内容
  - ✅ "多阶段 Docker 构建，生成带有健康检查的最小化 Node.js 生产镜像"

#### Complexity (复杂度)
基于行数、结构深度、定义数量综合判断:
- `simple`: <50 非空行，结构简单
- `moderate`: 50-200 非空行，有一定结构
- `complex`: >200 非空行，多层嵌套或复杂逻辑

#### Tags (标签)
3-5 个小写连字符关键词:

**代码文件标签:**
- `entry-point`, `utility`, `api-handler`, `data-model`
- `middleware`, `component`, `hook`, `service`
- `test`, `config`, `factory`, `singleton`

**非代码文件标签:**
- `documentation`, `configuration`, `infrastructure`
- `database`, `ci-cd`, `deployment`, `containerization`

**自动识别规则:**
- 文件名含 `.test.`/`.spec.` → `test`
- 导出 `*Handler`/`*Controller` 类 → `api-handler`
- `index.ts` 在目录根且有 re-exports → `barrel`
- `Dockerfile` → `containerization`, `infrastructure`
- `.github/workflows/*` → `ci-cd`, `deployment`

### 3.4 边的创建规则

#### 结构边 (Structural)

| 边类型 | 创建条件 | 权重 | 方向 |
|-------|---------|------|------|
| `contains` | 文件包含函数/类节点 | 1.0 | forward |
| `imports` | 文件导入另一文件 (使用 batchImportData) | 0.7 | forward |
| `exports` | 模块导出符号 | 0.9 | forward |
| `inherits` | 类继承另一类 | 0.9 | forward |
| `implements` | 类实现接口 | 0.9 | forward |

#### 行为边 (Behavioral)

| 边类型 | 创建条件 | 权重 | 方向 |
|-------|---------|------|------|
| `calls` | 函数调用另一函数 (从 callGraph 推断) | 0.8 | forward |
| `subscribes` | 订阅事件 | 0.7 | forward |
| `publishes` | 发布事件 | 0.7 | forward |
| `middleware` | 中间件拦截请求 | 0.6 | forward |

#### 数据流边 (Data Flow)

| 边类型 | 创建条件 | 权重 |
|-------|---------|------|
| `reads_from` | 从数据库/文件读取 | 0.8 |
| `writes_to` | 写入数据库/文件 | 0.8 |
| `transforms` | 转换数据格式 | 0.7 |
| `validates` | 验证数据 | 0.7 |

#### 依赖边 (Dependencies)

| 边类型 | 创建条件 | 权重 |
|-------|---------|------|
| `depends_on` | 依赖外部服务/模块 | 0.8 |
| `tested_by` | 被测试文件覆盖 | 0.9 |
| `configures` | 配置另一组件 | 0.7 |

### 3.5 跨批次边处理 (neighborMap)

当文件分布在多个批次处理时，使用 `neighborMap` 解决跨批次引用:

```javascript
// neighborMap 结构
{
  "src/index.ts": [
    {
      "path": "src/utils.ts",
      "batchIndex": 2,
      "symbols": ["formatDate", "sanitize", "validateEmail"]
    }
  ]
}

// 创建跨批次调用边
if (sourceCode.includes("formatDate") && 
    neighbor.symbols.includes("formatDate")) {
  edges.push({
    source: "function:src/index.ts:handleRequest",
    target: "function:src/utils.ts:formatDate",
    type: "calls",
    weight: 0.8
  });
}
```

## 四、Phase 3: 图谱构建 (GraphBuilder)

### 4.1 节点管理

```typescript
class GraphBuilder {
  private nodes: GraphNode[] = [];
  private edges: GraphEdge[] = [];
  private nodeIds = new Set<string>();  // 去重
  private edgeKeys = new Set<string>(); // 去重
  
  // 添加文件节点
  addFile(filePath: string, meta: FileMeta): void;
  
  // 添加带分析的文件节点 (含函数/类)
  addFileWithAnalysis(
    filePath: string,
    analysis: StructuralAnalysis,
    meta: FileAnalysisMeta
  ): void;
  
  // 添加非代码文件节点
  addNonCodeFile(filePath: string, meta: NonCodeFileMeta): string;
  
  // 添加子节点 (definitions, services, endpoints 等)
  addChildNode(node: GraphNode, parentId: string): void;
}
```

### 4.2 边去重机制

```typescript
addImportEdge(fromFile: string, toFile: string): void {
  const key = `imports|file:${fromFile}|file:${toFile}`;
  if (this.edgeKeys.has(key)) return;  // 已存在则跳过
  this.edgeKeys.add(key);
  this.edges.push({
    source: `file:${fromFile}`,
    target: `file:${toFile}`,
    type: "imports",
    direction: "forward",
    weight: 0.7
  });
}

addCallEdge(callerFile, callerFunc, calleeFile, calleeFunc): void {
  const key = `calls|function:${callerFile}:${callerFunc}|function:${calleeFile}:${calleeFunc}`;
  if (this.edgeKeys.has(key)) return;
  this.edgeKeys.add(key);
  // ... 添加边
}
```

### 4.3 非代码文件的子节点创建

对于包含结构化定义的非代码文件，创建层级节点:

```typescript
addNonCodeFileWithAnalysis(filePath: string, meta: NonCodeFileAnalysisMeta): void {
  const fileId = this.addNonCodeFile(filePath, meta);
  
  // 为定义创建子节点 (tables, schemas)
  for (const def of meta.definitions ?? []) {
    this.addChildNode({
      id: `${def.kind}:${filePath}:${def.name}`,
      type: this.mapKindToNodeType(def.kind),  // table/schema/resource
      name: def.name,
      filePath,
      summary: `${def.kind}: ${def.name} (${def.fields.length} fields)`
    }, fileId);  // parentId
  }
  
  // 为服务创建子节点 (Docker services)
  for (const svc of meta.services ?? []) {
    this.addChildNode({
      id: `service:${filePath}:${svc.name}`,
      type: "service",
      name: svc.name,
      summary: `Service ${svc.name}${svc.image ? ` (image: ${svc.image})` : ""}`
    }, fileId);
  }
  
  // 为端点创建子节点 (API endpoints)
  for (const ep of meta.endpoints ?? []) {
    const name = `${ep.method ?? ""} ${ep.path}`.trim();
    this.addChildNode({
      id: `endpoint:${filePath}:${ep.path}`,
      type: "endpoint",
      name,
      summary: `Endpoint: ${name}`
    }, fileId);
  }
}
```

### 4.4 Kind 到节点类型映射

```typescript
const KIND_TO_NODE_TYPE: Record<string, GraphNode["type"]> = {
  table: "table",
  view: "table",
  index: "table",
  message: "schema",      // Protobuf
  type: "schema",         // GraphQL
  enum: "schema",
  resource: "resource",   // Terraform
  module: "resource",
  service: "service",     // Docker
  deployment: "service",
  job: "pipeline",        // CI/CD
  stage: "pipeline",
  target: "pipeline",     // Makefile
  route: "endpoint",      // Express
  query: "endpoint",      // GraphQL
  mutation: "endpoint",
  variable: "config",
  output: "config",
};
```

## 五、Phase 4: 后处理

### 5.1 LayerDetector (架构分层检测)

自动检测项目的逻辑分层结构:

```typescript
class LayerDetector {
  detectLayers(nodes: GraphNode[], edges: GraphEdge[]): Layer[] {
    // 基于节点类型和路径模式识别分层
    const layers: Layer[] = [];
    
    // API 层：包含 endpoint/controller/route 节点
    const apiNodes = nodes.filter(n => 
      n.type === "endpoint" || 
      n.filePath?.includes("/controller/") ||
      n.filePath?.includes("/route/")
    );
    if (apiNodes.length > 0) {
      layers.push({
        id: "layer-api",
        name: "API Layer",
        description: "处理 HTTP 请求和响应",
        nodeIds: apiNodes.map(n => n.id)
      });
    }
    
    // 服务层：包含 service/business 相关文件
    const serviceNodes = nodes.filter(n =>
      n.filePath?.includes("/service/") ||
      n.tags.includes("business-logic")
    );
    
    // 数据层：包含 table/repository/model 节点
    const dataNodes = nodes.filter(n =>
      n.type === "table" ||
      n.filePath?.includes("/model/") ||
      n.filePath?.includes("/repository/")
    );
    
    return layers;
  }
}
```

### 5.2 TourGenerator (学习导览生成)

生成循序渐进的代码库学习路径:

```typescript
class TourGenerator {
  generateTour(nodes: GraphNode[], edges: GraphEdge[]): TourStep[] {
    const tour: TourStep[] = [];
    
    // Step 1: 入口点
    const entryPoints = nodes.filter(n => n.tags.includes("entry-point"));
    tour.push({
      order: 1,
      title: "应用入口",
      description: "从这里开始了解应用的启动流程",
      nodeIds: entryPoints.slice(0, 3).map(n => n.id),
      languageLesson: "main 函数是程序执行的起点..."
    });
    
    // Step 2: 核心业务逻辑
    const coreServices = nodes.filter(n => 
      n.type === "class" && n.tags.includes("service")
    );
    tour.push({
      order: 2,
      title: "核心服务",
      description: "这些类实现了主要业务逻辑",
      nodeIds: coreServices.slice(0, 5).map(n => n.id)
    });
    
    // Step 3: 数据模型
    const models = nodes.filter(n => 
      n.type === "class" && n.tags.includes("data-model")
    );
    tour.push({
      order: 3,
      title: "数据模型",
      description: "理解应用的数据结构",
      nodeIds: models.slice(0, 5).map(n => n.id)
    });
    
    return tour;
  }
}
```

### 5.3 图谱合并脚本

处理批量分析后的图谱合并:

```python
# merge-batch-graphs.py
def merge_graphs(batch_graphs: List[KnowledgeGraph]) -> KnowledgeGraph:
    merged = {
        "version": "1.0.0",
        "project": batch_graphs[0]["project"],
        "nodes": [],
        "edges": [],
        "layers": [],
        "tour": []
    }
    
    seen_nodes = set()
    seen_edges = set()
    
    for graph in batch_graphs:
        # 合并节点 (去重)
        for node in graph["nodes"]:
            if node["id"] not in seen_nodes:
                merged["nodes"].append(node)
                seen_nodes.add(node["id"])
        
        # 合并边 (去重)
        for edge in graph["edges"]:
            edge_key = f"{edge['source']}->{edge['target']}:{edge['type']}"
            if edge_key not in seen_edges:
                merged["edges"].append(edge)
                seen_edges.add(edge_key)
    
    # 移除悬空边 (目标节点不存在)
    node_ids = {n["id"] for n in merged["nodes"]}
    merged["edges"] = [
        e for e in merged["edges"]
        if e["source"] in node_ids and e["target"] in node_ids
    ]
    
    return merged
```

## 六、领域图谱提取 (Domain Graph)

### 6.1 领域上下文提取 (extract-domain-context.py)

扫描项目识别业务领域相关的入口点:

```python
ENTRY_POINT_PATTERNS = [
    # HTTP 路由
    ("http", "Express/Koa route", 
     r"""(?:app|router|server)\s*\.\s*(?:get|post|put|patch|delete)\s*\(\s*['"](/[^'"]*?)['"]"""),
    
    # Flask/FastAPI装饰器
    ("http", "Decorator route",
     r"""@(?:route|get|post|put|api_view)\s*\(\s*['"](/[^'"]*?)['"]"""),
    
    # CLI 命令
    ("cli", "CLI command",
     r"""\.command\s*\(\s*['"]([\w\-:]+)['"]"""),
    
    # 事件监听器
    ("event", "Event listener",
     r"""\.on\s*\(\s*['"]([\w\-.:.]+)['"]"""),
    
    # Cron 定时任务
    ("cron", "Cron schedule",
     r"""@?(?:Cron|Schedule)\s*\(\s*['"]([^'"]+)['"]"""),
]

def detect_entry_points(root: Path, file_paths: list[str]) -> list[dict]:
    entry_points = []
    for rel_path in file_paths:
        content = (root / rel_path).read_text()
        for entry_type, description, pattern in ENTRY_POINT_PATTERNS:
            for match in pattern.finditer(content):
                line_no = content[:match.start()].count("\n") + 1
                entry_points.append({
                    "file": rel_path,
                    "line": line_no,
                    "type": entry_type,
                    "description": description,
                    "match": match.group(0)[:120],
                    "snippet": extract_snippet(content, line_no)
                })
    return entry_points
```

### 6.2 领域图谱结构

```json
{
  "version": "1.0.0",
  "kind": "domain",
  "project": { ... },
  "nodes": [
    {
      "id": "domain:user-management",
      "type": "domain",
      "name": "User Management",
      "summary": "处理用户注册、认证和权限管理",
      "domainMeta": {
        "entities": ["User", "Role", "Permission"],
        "businessRules": ["用户邮箱必须唯一", "密码需符合复杂度要求"],
        "entryPoint": "POST /api/users",
        "entryType": "http"
      }
    },
    {
      "id": "flow:user-registration",
      "type": "flow",
      "name": "User Registration",
      "summary": "新用户注册流程"
    },
    {
      "id": "step:validate-email",
      "type": "step",
      "name": "Validate Email",
      "summary": "验证邮箱格式和唯一性"
    }
  ],
  "edges": [
    {
      "source": "domain:user-management",
      "target": "flow:user-registration",
      "type": "contains_flow",
      "weight": 1.0
    },
    {
      "source": "flow:user-registration",
      "target": "step:validate-email",
      "type": "flow_step",
      "weight": 0.1
    },
    {
      "source": "domain:user-management",
      "target": "domain:order-processing",
      "type": "cross_domain",
      "description": "用户下单时需要验证用户状态"
    }
  ]
}
```

### 6.3 领域元数据 (DomainMeta)

```typescript
interface DomainMeta {
  entities?: string[];              // 业务实体
  businessRules?: string[];         // 业务规则
  crossDomainInteractions?: string[]; // 跨域交互
  entryPoint?: string;              // 入口点 (路径或命令)
  entryType?: "http" | "cli" | "event" | "cron" | "manual";
}
```

## 七、输出格式

### 7.1 完整图谱结构

```typescript
interface KnowledgeGraph {
  version: string;                  // "1.0.0"
  kind?: "codebase" | "domain";     // 图谱类型
  project: ProjectMeta;
  nodes: GraphNode[];
  edges: GraphEdge[];
  layers: Layer[];
  tour: TourStep[];
}

interface ProjectMeta {
  name: string;
  languages: string[];
  frameworks: string[];
  description: string;
  analyzedAt: string;               // ISO 8601
  gitCommitHash: string;
}

interface GraphNode {
  id: string;
  type: NodeType;
  name: string;
  filePath?: string;
  lineRange?: [number, number];
  summary: string;
  tags: string[];
  complexity: "simple" | "moderate" | "complex";
  languageNotes?: string;
  domainMeta?: DomainMeta;
  knowledgeMeta?: KnowledgeMeta;
}

interface GraphEdge {
  source: string;
  target: string;
  type: EdgeType;
  direction: "forward" | "backward" | "bidirectional";
  description?: string;
  weight: number;  // 0-1
}
```

### 7.2 节点类型全集 (21 种)

**代码节点 (5 种):**
- `file` - 源代码文件
- `function` - 函数/方法
- `class` - 类/接口/类型
- `module` - 逻辑模块/包
- `concept` - 抽象概念/模式

**非代码节点 (8 种):**
- `config` - 配置文件
- `document` - 文档
- `service` - Docker/K8s服务
- `table` - 数据库表
- `endpoint` - API 端点
- `pipeline` - CI/CD流水线
- `schema` - GraphQL/Protobuf schema
- `resource` - Terraform/CloudFormation资源

**领域节点 (3 种):**
- `domain` - 业务域
- `flow` - 业务流程
- `step` - 流程步骤

**知识节点 (5 种):**
- `article` - 文章
- `entity` - 实体
- `topic` - 主题
- `claim` - 声明/论点
- `source` - 来源

### 7.3 边类型全集 (35 种)

| 分类 | 边类型 |
|-----|-------|
| Structural | `imports`, `exports`, `contains`, `inherits`, `implements` |
| Behavioral | `calls`, `subscribes`, `publishes`, `middleware` |
| Data flow | `reads_from`, `writes_to`, `transforms`, `validates` |
| Dependencies | `depends_on`, `tested_by`, `configures` |
| Semantic | `related`, `similar_to` |
| Infrastructure | `deploys`, `serves`, `provisions`, `triggers` |
| Schema/Data | `migrates`, `documents`, `routes`, `defines_schema` |
| Domain | `contains_flow`, `flow_step`, `cross_domain` |
| Knowledge | `cites`, `contradicts`, `builds_on`, `exemplifies`, `categorized_under`, `authored_by` |

## 八、关键设计决策

### 8.1 两阶段分析架构

**Phase 1 (确定性提取):**
- 使用 tree-sitter 和专用解析器
- 提取客观结构信息 (函数名、行号、导入)
- 无 LLM 参与，结果可重现

**Phase 2 (语义分析):**
- LLM Agent 基于结构数据进行语义理解
- 生成摘要、标签、复杂度评级
- 创建语义边 (calls, related 等)

**优势:**
- 分离确定性和模糊性任务
- 减少 LLM token 消耗
- 提高结果一致性

### 8.2 批量处理策略

```
项目文件 → 分组 (按目录/大小) → 并行处理批次 → 合并结果
              ↓
         每批 ~20-50 文件
              ↓
    避免上下文超限 + 提高并发
```

### 8.3 跨批次引用解决

```
Batch 1: src/index.ts          Batch 2: src/utils.ts
         imports ./utils                  exports formatDate
              ↓                                   ↑
         neighborMap 记录跨批次符号引用
              ↓
    合并时创建 calls 边：index.handleRequest → utils.formatDate
```

### 8.4 优雅降级机制

```typescript
analyzeFile(filePath, content): StructuralAnalysis {
  const plugin = registry.getPluginForFile(filePath);
  
  if (!plugin) {
    // 无匹配解析器 → 返回空结构，依赖 LLM 补充
    return { functions: [], classes: [], imports: [], exports: [] };
  }
  
  try {
    return plugin.analyzeFile(filePath, content);
  } catch (err) {
    // 解析失败 → 降级为基本指标
    console.warn(`Parser failed for ${filePath}: ${err.message}`);
    return { functions: [], classes: [], imports: [], exports: [] };
  }
}
```

## 九、性能优化

### 9.1 增量分析

```typescript
// 仅分析自上次分析后变更的文件
const changedFiles = await git.diffSince(lastAnalyzedCommit);
const unchangedGraphs = loadCachedGraphs(excluding(changedFiles));
const newGraphs = await analyzeBatch(changedFiles);
const mergedGraph = merge(unchangedGraphs, newGraphs);
```

### 9.2 并行处理

```bash
# 同时运行多个 file-analyzer agent
for batch in batches; do
  claude --skill file-analyzer --batch $batch &
done
wait

# 然后合并结果
python merge-batch-graphs.py
```

### 9.3 文件大小限制

```python
MAX_FILES_PER_BATCH = 50
MAX_LINES_PER_FILE = 1000  # 超过则截断预览
MAX_OUTPUT_BYTES = 512 * 1024  # 单批次输出上限
```

## 十、扩展点

### 10.1 添加新语言支持

1. 创建 `LanguageExtractor` 实现:
```typescript
class NewLangExtractor implements LanguageExtractor {
  languageIds = ["newlang"];
  
  extractStructure(rootNode: TreeSitterNode): StructuralAnalysis {
    // 遍历 AST 提取函数、类、导入
  }
  
  extractCallGraph(rootNode: TreeSitterNode): CallGraphEntry[] {
    // 提取调用关系
  }
}
```

2. 注册到 `builtinExtractors` 数组

3. 添加语言配置到 `builtinLanguageConfigs`:
```typescript
{
  id: "newlang",
  extensions: [".nl"],
  treeSitter: {
    wasmPackage: "tree-sitter-newlang",
    wasmFile: "tree-sitter-newlang.wasm"
  }
}
```

### 10.2 添加新文件类型解析器

```typescript
class CustomConfigParser implements AnalyzerPlugin {
  name = "custom-config-parser";
  languages = ["custom-config"];
  
  analyzeFile(filePath: string, content: string): StructuralAnalysis {
    // 自定义解析逻辑
    return {
      functions: [],
      classes: [],
      imports: [],
      exports: [],
      sections: extractSections(content),
      definitions: extractDefinitions(content)
    };
  }
}

// 注册到 PluginRegistry
registry.register(new CustomConfigParser());
```

### 10.3 自定义边类型

在 `types.ts` 中扩展 `EdgeType`:

```typescript
export type EdgeType =
  | "imports" | "calls" | ...  // 现有类型
  | "custom_relation";         // 新类型
```

然后在 file-analyzer 的提示词中添加创建规则:

```markdown
### Custom Edges
- `custom_relation`: When file A custom_relates to file B...
```

## 十一、调试与验证

### 11.1 中间产物检查

```bash
# 查看结构提取结果
cat .understand-anything/tmp/ua-file-extract-results-0.json | jq '.results[0]'

# 查看单文件图谱
cat .understand-anything/graphs/batch-0.json | jq '.nodes | length'

# 验证边完整性
cat .understand-anything/knowledge-graph.json | jq '
  [.edges[] | select(.target as $t | .nodes | map(.id) | contains([$t]) | not)] | length
'
# 应返回 0 (无悬空边)
```

### 11.2 单元测试

```typescript
// packages/core/src/analyzer/graph-builder.test.ts
describe('GraphBuilder', () => {
  it('should deduplicate nodes with same ID', () => {
    const builder = new GraphBuilder('test-project', 'abc123');
    builder.addFile('src/index.ts', { summary: 'Main entry', tags: [], complexity: 'simple' });
    builder.addFile('src/index.ts', { summary: 'Duplicate', tags: [], complexity: 'simple' });
    
    const graph = builder.build();
    expect(graph.nodes.filter(n => n.filePath === 'src/index.ts')).toHaveLength(1);
  });
  
  it('should create contains edges for functions', () => {
    const builder = new GraphBuilder('test-project', 'abc123');
    const analysis: StructuralAnalysis = {
      functions: [{ name: 'main', lineRange: [1, 10], params: [] }],
      classes: [],
      imports: [],
      exports: []
    };
    
    builder.addFileWithAnalysis('src/index.ts', analysis, {
      summaries: { main: 'Entry point' },
      fileSummary: 'Main file',
      tags: [],
      complexity: 'simple'
    });
    
    const graph = builder.build();
    const containsEdges = graph.edges.filter(e => e.type === 'contains');
    expect(containsEdges).toHaveLength(1);
    expect(containsEdges[0].target).toBe('function:src/index.ts:main');
  });
});
```

## 十二、总结

文本转图谱流程的核心特点:

1. **混合分析策略**: tree-sitter(确定性) + LLM(语义理解)
2. **插件化架构**: 通过 PluginRegistry 统一管理解析器
3. **批量并行处理**: 支持大规模代码库分析
4. **跨批次引用解决**: neighborMap 机制保证边完整性
5. **优雅降级**: 解析失败时仍能生成基础图谱
6. **丰富语义建模**: 35 种边类型表达复杂关系
7. **领域感知**: 支持业务域/流程/步骤的额外抽象层

该流程能够处理从几行脚本到百万行代码库的各种规模项目，生成可用于导航、问答、影响分析的语义知识图谱。
