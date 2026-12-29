# SellerFlow AI：贡献者与编码 Agent 指南

SellerFlow AI 是一个面向生产环境的 CommerceOps 执行服务。它将上游商品事实和运营意图转化为有证据支撑的建议、受治理的动作、外部回执和审计轨迹。修改行为前，请先阅读 `docs/vision.md`、`docs/architecture.md` 和 `docs/roadmap.md`。

## 当前状态

M0 是工程底座：包含类型化配置、FastAPI 健康检查、稳定错误契约、请求关联、白名单 JSON 日志、OpenTelemetry 入站追踪、自动化测试、容器声明和已验证的 GitHub Actions CI。托管 CI 已通过质量门禁并成功构建运行时镜像；本机 Docker 运行仍未验证。目前还没有数据库、工作流运行时、AI Agent 或平台连接器。不要把计划中的能力描述成已经实现。

## 工作约定

- 按小型纵向里程碑推进。先写清验收行为，再实现、测试，并在同一次变更中更新架构、ADR、运行手册、Java 对照说明和面试笔记。
- 用户有扎实的 Java/Spring/JUnit 经验，正在学习 Python 工具链。要用具体的 Java 对照解释 Python 机制，并把关键控制流写得足够清晰，让用户能在面试中讲明白。
- 使用 Python 3.12+、`uv`、`src/sellerflow/`、边界上的 Pydantic v2、完整类型标注、Ruff、Pyright strict、pytest 和 pytest-asyncio。锁文件必须提交；依赖变更要通过 `uv` 完成，不能手动修改 `uv.lock`。
- 使用库 API 时优先查官方一手文档；实现前验证对版本敏感的行为。只锁定经过实际测试的稳定版本。

## 学习和教学约定

用户明确要求结合自己已有的 Java 后端经验学习本项目。这是每个新对话、每个里程碑都要遵守的长期偏好：

- 默认用中文讲解。代码标识符、命令、协议名和原始错误文本保持原文，再说明它们在中文里的含义。
- 引入新的 Python 概念前，先对应到最接近的 Java/Spring/Maven/JUnit/SQL/事务概念，再讲 Python 的写法。必须指出类比在哪里不成立；不能暗示 asyncio 和虚拟线程、`ContextVar` 和绑定线程的 MDC 完全相同。
- 围绕一条可执行的请求、状态迁移或可靠性场景做即时讲解。不要从遍历每个框架开始，也不要一次倾倒整个里程碑的代码。每节课只回答一个用户当前能在仓库中看到的具体问题。
- 遵循简短的教学闭环：一句学习目标；Java 对照；精确的源文件和调用顺序；能观察行为的命令或测试；关键区别与权衡；一两个检查理解的问题。如果用户答不出来，只重讲那一个概念。
- 改代码前先解释原因和要改的小边界。改完后说明改了什么、去哪里看、如何运行、预期结果，以及哪些部分尚未验证。用户可以让 AI 负责写代码，但必须能讲清设计与关键决策，不能盲目复制。
- 每节课后更新 `docs/learning/learning-plan.md`，记录真实进度和下一小步。新增了值得长期保留的 Java 对照、调试经验或面试解释时，同步更新 `docs/learning/m0-zh-CN.md` 或后续中文学习资料。用户没有实际运行或明确确认前，不要把动手练习标成完成。

## 分支、提交与评审约定

- `main` 是受保护的稳定主干，只通过 Pull Request 合并。不要直接在 `main` 上提交；开始任务前先从最新 `main` 创建短生命周期分支。
- 分支名使用小写英文、数字和连字符，按目标选择 `feat/`、`fix/`、`docs/`、`test/`、`refactor/`、`chore/` 或 `ci/` 前缀。一个分支只解决一个问题，合并后删除。
- 新增提交说明、PR 标题与正文、评审意见、Issue 和贡献文档都用中文。提交标题采用 `<type>(<scope>): <中文摘要>`；`feat`、`fix`、`docs` 等 Conventional Commits 类型前缀保留英文，冒号后的摘要与正文用中文。早期已公开的英文提交不改写历史。
- PR 必须通过 `Python quality gates` 和 `Container build smoke check`。使用 Squash 合并，PR 标题会成为主分支最终提交标题。具体步骤、类型表和评审要求见 `CONTRIBUTING.md` 与 `docs/adr/0002-trunk-based-collaboration.md`。
- 不允许为了赶进度绕过分支保护、必需检查或评审。紧急修复同样使用较小的 `fix/<主题>` 分支和 PR；确需调整保护规则时，先记录原因与恢复条件。

## 架构规则

- 本服务拥有任务、证据、AI Artifact、策略决策、审批、执行命令、外部回执、对账、Outbox 事件和审计记录。商品主数据属于上游系统。
- FastAPI 是薄接口边界，负责鉴权、校验、创建任务、查询、审批、暂停和 Webhook。业务决策必须放在路由函数之外。
- 只使用一个编排运行时。选定的是 LangGraph `StateGraph`；Celery 只投递唤醒或触发消息。不要引入 Temporal 或第二套 Agent 框架。
- 硬性限制以及允许/拒绝决策由确定性规则负责。LLM Agent 产出类型化建议和解释。绝不能让模型直接调用任意外部写入工具。
- 外部写入前先持久化本地意图。使用命令身份、写前查询、平台幂等能力或唯一业务标识，并进行写后验证。发送后超时属于 `unknown`：必须先对账再决定是否重试。分类为瞬时失败时，可以在策略允许的范围内重试；永久失败必须停止或转人工。
- 业务状态的可靠事实来源是 PostgreSQL。Redis/Celery 只保证至少一次投递，因此每个投递处理函数都必须幂等。检查点只是恢复数据，不能替代领域状态机或审计日志。
- 对未知结果、缺失证据、事实冲突或过期版本，凡是错误写入可能造成不安全后果的场景，都必须默认拒绝。

## 安全与隐私

- 禁止提交 `.env`、Token、Cookie、私有店铺数据、原始 Webhook 负载或客户信息。不要让用户在聊天中粘贴密钥。真实凭据只放在本地 `.env` 或部署环境的密钥管理系统中；仓库只提交 `.env.example` 中的变量名和安全默认值。
- 日志使用显式白名单。不要记录请求体、请求头、凭据、完整 Prompt、原始商品负载或任意额外字段。M0 刻意移除了异常消息和源码行，因为两者都可能携带敏感值。
- Shopify 真实验证只能通过官方 API 操作合法授权的开发商店。禁止验证码绕过、浏览器 stealth、未授权抓取或规避限流。
- 跨越 HTTP、Celery 消息、Outbox 事件和出站调用时，必须保留 W3C Trace Context。关联 ID 只用于可观测性，绝不能作为认证或租户授权依据。

## 命令和质量门禁

在仓库根目录运行：

```powershell
uv sync --all-groups
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
uv run sellerflow
```

`uv sync` 首次执行需要网络下载依赖。普通测试不得依赖 Docker、Redis、PostgreSQL、模型提供方、Collector 或平台凭据。后续引入 PostgreSQL/Redis 集成测试时，要明确标记，并保留在未安装 Docker 的机器上仍可运行的单元测试路径。原始开发用 Windows 主机上的 Docker 守护进程当时不可用，所以本机容器运行和 Compose 启动尚未验证；GitHub 托管 Runner 的镜像构建不等于容器运行验证。

## 项目级 Skills

处理匹配任务前，先加载对应的仓库 Skill：

| Skill | 何时使用 |
| --- | --- |
| `python-service-bootstrap` | 修改依赖、配置、日志、错误契约、包结构或质量门禁 |
| `langgraph-workflow-development` | 设计或修改类型化工作流状态、节点、边、检查点或人工中断 |
| `reliable-tool-gateway` | 增加连接器、外部命令、重试、对账、Outbox 投递或审计 |
| `observability-and-testing` | 增加 Span、指标、链路传播、确定性遥测测试或故障注入 |
| `architecture-and-learning` | 关闭里程碑、记录 ADR、更新图与运行手册，或准备面试讲解 |

Skills 只规定如何按当前架构执行，不授权任何外部写入。执行真实远程写操作前，必须明确目标店铺、动作、停止条件和验证证据。优先选择最小的授权测试对象；遇到结果不明的写入，未完成对账前绝不能重复执行。

## 里程碑完成定义

行为和失败路径都有测试；锁文件是最新的；Ruff、Pyright 和 pytest 全部通过；文档与实际观察到的行为一致；新增遥测遵守字段约定；最终汇报明确区分实际运行过的验证和尚未验证的部分。除非新组件能消除当前纵向闭环中的具体风险，否则不要增加框架或基础设施。
