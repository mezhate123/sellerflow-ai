# SellerFlow AI

**CommerceOps AI 执行服务**：一个 Python 微服务，将上游商品事实与运营意图转化为有证据支撑的建议、确定性策略决策、可追责的人工审批、可靠的电商平台动作、写后回查回执以及完整审计轨迹。

> **当前状态：M0 工程底座。** 已实现服务边界、可观测性基础、自动化测试、项目级 Skills，并通过 GitHub Actions 验证了质量门禁和容器镜像构建。持久化工作流、AI Agent 与 Shopify 执行属于后续里程碑，目前尚未实现。M0 阶段不宣称已经取得 Shopify 真实执行证据，也不代表服务已经可以用于生产环境管理商品。

## 为什么做这个项目

概率型 Agent 可以提出有价值的内容建议，但“回答看起来合理”并不等于获得了修改线上商品的权限。SellerFlow 将不同职责明确分开：

- **类型化 Agent 负责提出建议。** 证据分析、Listing 生成和独立风险审查分别产出带版本的结构化 Artifact，并引用上游提供的事实依据。
- **确定性规则负责决定是否允许。** 资料完整度、毛利、价格边界、风险阈值、返工上限和审批要求都是可测试的普通代码。
- **持久化工作流负责可靠执行。** 计划使用 LangGraph `StateGraph` 显式管理状态、条件路由、有界循环、人工中断与恢复，以及基于 PostgreSQL 检查点的崩溃恢复。
- **Tool Gateway 负责安全写入。** 外部调用使用本地命令 ID、幂等、明确超时、至少一次投递、写后回查回执，以及针对结果未知的对账机制。
- **运营人员可以追踪并审计每一次决策。** 关联 ID、链路、日志、指标、回执和只追加的审计记录分别回答不同问题，不能混为一谈。

第一版计划使用合法授权的 **Shopify 开发商店**，通过官方 GraphQL Admin API 完成真实验证。Amazon SP-API 属于后续工作。SellerFlow 不承诺选出盈利商品，也不使用 stealth 浏览器、验证码破解或规避限流等手段。

## 当前已经具备的能力

| 能力 | M0 当前行为 | 验证依据 |
| --- | --- | --- |
| 可复现的 Python 工程 | uv、Hatchling、`src/` 布局、Python 3.12.16、已提交的锁文件 | 依赖从锁文件安装；所有质量门禁均通过 uv 执行 |
| 类型化服务边界 | 不可变的 Pydantic Settings、启动时快速失败校验、安全的本地默认值 | 配置测试 |
| 薄 FastAPI 接口层 | 存活/就绪探针、Swagger UI、自动生成 OpenAPI | ASGI 与 OpenAPI 契约测试 |
| 稳定错误契约 | 对 404/405/422/500 返回脱敏的 `{"error": {code, message, request_id}}` | 异常处理器与意外失败测试 |
| 请求关联与日志 | 校验或生成 `X-Request-ID`、白名单 JSON 日志、异步安全的上下文清理 | 请求头、上下文清理与日志隐私测试 |
| OpenTelemetry 基础 | 配置 OTLP/HTTP 导出器、自动埋点 FastAPI、提取入站 W3C Trace Context | 导出的服务端 Span 与 JSON 日志共享传入的 trace ID |
| 工程质量门禁 | Ruff、Pyright strict、pytest/pytest-asyncio、异步 httpx ASGI 测试 | 21 个测试通过；0 个类型错误；格式与 Lint 通过 |
| 交付与持续集成 | 多阶段非 root Dockerfile、包含本地 Jaeger 的 Compose、GitHub Actions CI | 托管 CI 已成功运行质量门禁与镜像构建；本地容器运行仍待验证 |
| 协作体系 | `AGENTS.md`、README、架构、ADR、运行手册、路线图、术语表、Java 对照学习资料 | 五个项目级 Skills 均通过校验 |

目前尚未包含：鉴权与租户隔离、数据库模型与迁移、Redis/Celery、LangGraph、模型调用、策略引擎、审批、平台 Connector、Tool Gateway、对账、指标、签名 Webhook，以及任何真实店铺写入。

## 快速开始

前置条件：Python 3.12+ 与 [uv](https://docs.astral.sh/uv/)。uv 也可以自行安装 Python。

```powershell
git clone <your-repository-url> sellerflow-ai
cd sellerflow-ai
uv sync --all-groups
uv run sellerflow
```

在另一个终端中验证：

```powershell
$response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health/live' -Headers @{'X-Request-ID'='quickstart-1'}
$response.Content
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/ready'
```

打开 <http://127.0.0.1:8000/docs> 查看 OpenAPI 文档。默认进程输出白名单 JSON 日志，并将追踪数据通过 OTLP/HTTP 发往 `http://localhost:4318/v1/traces`。本地没有启动 Collector 不会阻塞 HTTP 请求。若只想安静地本地运行，可设置 `SELLERFLOW_OTEL_ENABLED=false`，或复制 [`.env.example`](.env.example) 为已被 Git 忽略的 `.env`。M0 不需要任何真实密钥。

## 质量门禁

```powershell
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
```

在原 Windows 主机上实际观察到：pytest `21 passed`，Pyright strict `0 errors, 0 warnings, 0 informations`，Ruff `All checks passed!`。此外已经启动真实 Uvicorn 进程并发送 HTTP 请求完成探测，详见[运行手册](docs/runbook.md)。提交 `7959693` 推送后，[GitHub Actions CI #52521931430](https://github.com/mezhate123/sellerflow-ai/actions/runs/52521931430) 的两个任务均为 `success`：Ubuntu 托管 Runner 完成格式、Lint、严格类型检查、测试以及运行时镜像构建。本机 Docker 守护进程当时不可用，因此本机镜像构建、容器运行和 Compose 多服务启动仍未验证；托管 CI 目前也只构建镜像，没有启动容器做运行探测。

## M0 架构

```mermaid
flowchart LR
    Caller[HTTP 调用方] -->|请求 + traceparent| OTel[OTel FastAPI 自动埋点]
    OTel --> Corr[RequestContextMiddleware]
    Corr --> Routes[健康检查路由]
    Corr --> Errors[脱敏错误响应]
    OTel -. 当前 Span ID .-> Logs[白名单 JSON 日志 / stdout]
    Corr -. request_id .-> Logs
    OTel -->|启用时的 OTLP HTTP| Backend[Jaeger 或任意 OTLP 后端]
```

实际 M0 进程与明确标注为计划中的 v1 系统见[架构文档](docs/architecture.md)。[ADR-0001](docs/adr/0001-technology-stack.md) 说明了为什么选择 Python、FastAPI、LangGraph、PostgreSQL、Celery/Redis、httpx 与 OpenTelemetry，以及为何放弃其他方案。

## 仓库结构

```text
.
|-- src/sellerflow/
|   |-- app.py                 # 应用组合根
|   |-- config.py              # 类型化环境配置
|   |-- main.py / cli.py       # 进程入口
|   |-- api/                   # 薄路由、Schema、错误契约、纯 ASGI 中间件
|   `-- observability/         # 上下文、JSON 日志、OTel 配置
|-- tests/                     # 行为、隐私与遥测不变量测试
|-- docs/                      # 范围、架构、ADR、API、运行手册、路线图、学习资料
|-- .agents/skills/            # 五个项目专属 Codex Skills
|-- AGENTS.md                  # 长期有效的贡献者与编码 Agent 约定
|-- Dockerfile, compose.yaml   # 镜像已由托管 CI 构建；本机尚未验证 Docker 运行
|-- pyproject.toml, uv.lock    # 依赖意图与精确解析结果
`-- .github/workflows/ci.yml   # 格式、Lint、类型、测试、容器构建
```

## 路线图

| 里程碑 | 目标结果 |
| --- | --- |
| **M0** | 工程底座与入站可观测性基础（当前状态） |
| **M1** | PostgreSQL 领域模型、数据库迁移、显式状态机、事务与约束 |
| **M2** | 类型化 Shopify Connector 契约，以及脱敏的官方开发商店执行证据 |
| **M3** | LangGraph 工作流、三个独立结构化 Agent、持久化检查点与人工中断、Celery 唤醒 |
| **M4** | 策略、审批、受治理的 Tool Gateway、幂等、对账、审计与签名事件 |
| **M5** | 完整可观测性、Docker 部署演练、故障注入、发布与贡献文档 |

每个里程碑的验收证据见[路线图](docs/roadmap.md)。

## 文档导航

- [愿景与范围](docs/vision.md)：数据与职责边界、设计原则、诚实的成功标准
- [架构](docs/architecture.md)：实际 M0 边界、计划中的 v1 调用流与事务模型
- [ADR-0001](docs/adr/0001-technology-stack.md)：最终技术选型、理由、替代方案与后果
- [领域术语](docs/glossary.md)：证据、Artifact、审批、命令、回执与未知结果
- [计划中的状态机](docs/state-machine.md)：任务生命周期与可靠命令协议
- [M0 API 契约](docs/api.md)：健康探针、关联请求头、错误响应与当前限制
- [运行手册](docs/runbook.md)：安装、配置、探测、故障诊断、Docker 步骤与限制
- [中文贡献指南](CONTRIBUTING.md)：分支模型、中文提交格式、PR 评审与合并规则
- [Java 到 Python 学习笔记](docs/learning/java-to-python.md)：Spring/JUnit 对照、调试、中间件顺序经验与面试自测
- [M0 中文学习交接](docs/learning/m0-zh-CN.md)：用 Java 经验解释关键设计、实际验收与面试自测
- [学习计划与当前进度](docs/learning/learning-plan.md)：每次只解决一个小问题，记录讲解与动手确认状态
- [用 Java 项目的眼光看 Python 工程结构](docs/learning/project-structure-zh-CN.md)：第一课，目录对照、入口文件与阅读顺序

## 贡献与安全

修改行为前请先阅读 [AGENTS.md](AGENTS.md)，并按任务加载 `.agents/skills/` 下对应的项目 Skill。协作采用受保护的 `main`、短生命周期任务分支和中文 Pull Request；提交说明使用 `feat(scope): 中文摘要` 等格式。完整步骤见[中文贡献指南](CONTRIBUTING.md)与 [ADR-0002](docs/adr/0002-trunk-based-collaboration.md)。

保持小步里程碑、为行为写测试，并同步更新文档。禁止提交 `.env`、访问令牌、私有店铺或客户数据以及未经脱敏的平台原始证据。公开维护联系方式后，安全问题应私下报告给维护者；不要在 Issue 中包含真实密钥。

## 许可证

[MIT](LICENSE) © 2026 SellerFlow AI contributors。
