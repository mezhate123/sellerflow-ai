# M0 中文学习交接：用 Java 经验讲清楚 Python 服务底座

M0 的定位是工程底座，不是完整 AI 产品。它已经具备可运行的服务进程、严格配置、统一错误契约、请求关联、结构化日志、OpenTelemetry 入站链路、自动化测试、项目 Skills、容器声明与已验证的 GitHub Actions CI。数据库、LangGraph、模型调用、审批、Tool Gateway 与 Shopify 真实写入都还没有实现，文档和汇报中必须保持这个边界。

## 本机实际验收

- Ruff 格式检查：38 个 Python 文件均已格式化；Lint 全部通过。
- Pyright strict：0 errors，0 warnings。
- pytest：21 passed。
- `uv lock --check`：锁文件与项目声明一致。
- `docker compose config --quiet`：Compose 语法可解析，但原始开发主机的 Docker 守护进程不可用，因此本机镜像构建、容器运行和 Compose 启动没有验证。
- GitHub Actions：提交 `7959693` 推送后，CI 运行 `52521931430` 于 2026-12-29 完成，两个任务均为 `success`。托管 Ubuntu Runner 上格式、Lint、Pyright strict、pytest 全部通过，并成功构建运行时镜像。容器任务只构建镜像，没有启动容器；本机 Docker 运行仍未验证。
- 真实启动本地 Uvicorn 进程，发送带 `X-Request-ID: smoke-real-process` 和已知 `traceparent` 的 HTTP 请求：返回 200，JSON 日志中 request ID 与传入 trace ID 完全一致。

## 目录与 Java 工具链对照

| Java 经验 | 本项目对应物 | 理解重点 |
| --- | --- | --- |
| Maven `pom.xml` | `pyproject.toml` | 声明项目、依赖范围、构建后端和工具配置 |
| Maven 实际解析结果 | `uv.lock` | 锁定精确版本与哈希，必须提交，不能手改 |
| Maven Wrapper | `uv` | 同时管理 Python 版本、虚拟环境和依赖 |
| JVM/classpath | `.venv` + Python 3.12 | 本地隔离环境，不提交；系统 Python 3.9 不参与项目 |
| `src/main/java` | `src/sellerflow` | 标准 `src` 布局，避免碰巧导入工作目录文件 |
| JUnit/MockMvc | pytest + httpx ASGI | 不占端口即可调用 ASGI 应用；异步测试用 pytest-asyncio |
| Checkstyle/SpotBugs | Ruff + Pyright | Ruff 负责格式与 Lint；Pyright 在运行前做严格静态类型分析 |
| Bean Validation DTO | Pydantic v2 | 在 HTTP/环境变量边界做运行时校验，和静态类型互补 |

关键源码入口：`src/sellerflow/app.py` 是组合根，对应一个非常薄的手写 Spring 配置类。没有容器扫描魔法，从上到下就能看清注册了哪些异常处理器、中间件、路由和 OTel instrumentation。测试调用同一个 `create_app(settings)`，像 Spring 测试 Profile 一样传入测试配置，并关闭真实 OTLP 导出。

`Settings(BaseSettings)` 类似 `@ConfigurationProperties`：`SELLERFLOW_` 前缀映射环境变量，Pydantic 校验非法端口或枚举值，`frozen=True` 让配置实例不可变。配置错误在启动阶段直接失败，不静默降级。M0 不含应用密钥；未来密钥用 `SecretStr` 和密钥管理系统，不写默认值、不进日志。

## 三个值得在面试里讲的工程细节

### 1. 为什么自己写纯 ASGI 中间件，而且把异常处理放在里面

`RequestContextMiddleware` 类似 Servlet Filter，直接接收 ASGI scope 与响应事件。它检查调用方传入的 `X-Request-ID`，只接受最长 128 位且字符受限的安全格式，否则生成随机 32 位十六进制 ID。ID 只用于关联日志，不能当认证、租户或幂等依据。

第一次测试未处理异常时发现：FastAPI/Starlette 的 `ServerErrorMiddleware` 位于用户中间件外层。异常从路由抛出后先穿过我们的 `finally`，上下文已经清理，外层才生成 500，所以响应丢失 `X-Request-ID`，错误日志也没有 request ID。最终在该中间件内捕获异常，在上下文仍有效时记录安全错误并直接输出统一 500 JSON。相当于拦截器必须理解容器 Filter 链顺序，不能以为 `@ControllerAdvice` 能保留线程 MDC。

### 2. 为什么日志不能直接记录异常堆栈

Java 里常用 `log.error("...", e)` 或把堆栈打进 JSON。但异常 message 可能包含 DSN、Token、用户输入或商品隐私。最初版本用 `traceback.format_list` 删除 message，测试仍发现它把抛出异常的源码行带出来了，而测试的源码行恰好含假的密钥字符串。

最终实现只记录异常全限定类型、文件、行号和函数名，不记录 message，也不记录源码行。并且不把原始 `exc_info` 挂到 LogRecord，而是用允许列表字段传递。测试挂载真正的 JSON Formatter，断言响应和日志都不含测试密钥。这比“我们注意不打日志”更有说服力：安全属性由自动化测试约束。

日志字段同样是允许列表，不会把 `extra` 里的 Authorization 等内容随便序列化。`ContextVar` 类似 MDC，但在 asyncio Task 中传播；绑定返回 token，必须在 `finally` reset，避免请求间串数据。

### 3. OpenTelemetry 为什么必须最后加

Starlette 后加入的 Middleware 在更外层。`create_app` 先加请求上下文中间件，再调用 `FastAPIInstrumentor.instrument_app`，所以 OTel 服务端 Span 包住我们的中间件，中间件写日志时能读取当前 Span 的 trace_id/span_id。如果顺序反了，Span 在写日志前已结束，日志里的 trace ID 会变空。

测试用 SDK 的 `InMemorySpanExporter` 替换 OTLP 网络导出，模拟调用方发送 W3C `traceparent`，断言导出的真实服务端 Span 与 JSON 日志拥有同一个 trace ID。真实进程 smoke test 也看到了传入 trace ID 进入 stdout JSON。这个证据只证明**入站提取和关联**；还没有证明 SQLAlchemy、Outbox、Celery、LangGraph、LLM 或出站 Shopify 的传播，那些到对应里程碑再补。

## 运行与调试方法

```powershell
uv sync --all-groups
uv run sellerflow
uv run pytest tests/test_errors.py -vv
uv run pytest tests/test_observability.py -vv --showlocals
uv run pyright
uv run ruff check .
```

VS Code 打开仓库后按提示安装 Python、Pylance、Ruff 扩展。`.vscode/settings.json` 已配置保存格式化和严格类型检查。在 `create_app`、中间件 `send_with_request_id` 或错误处理中设断点，用“Python: Module”运行 `sellerflow` 或选 pytest 测试调试。`uv run python -m sellerflow` 与 `uv run sellerflow` 等价；`sellerflow.main:app` 是 Uvicorn 导入路径。

本地读日志可将 `SELLERFLOW_LOG_FORMAT=console`，生产默认 JSON。没有 Jaeger 不必启动它；请求仍能工作，只是后台导出日志会提示连接失败。为了安静运行可设 `SELLERFLOW_OTEL_ENABLED=false`，但这样日志 trace_id 为空属预期。

## 面试自测与参考答案

1. **“为什么用 Pydantic 了还要 Pyright？”** Pydantic 在运行时校验外部输入，Pyright 在运行前检查内部函数、返回值和依赖调用。两者都不能替代行为测试。
2. **“怎么保证日志不泄密？”** 字段白名单、只记录匹配到的路由模板不记录原始 query/path、异常只记类型和栈帧位置、测试断言密钥不存在。请求体与 Header 默认不记录。
3. **“为什么 500 在中间件里处理？”** 外层 ServerErrorMiddleware 在用户中间件退出后才生成响应，会导致丢失 request ID 上下文。测试实际暴露过这个问题，再改为在上下文未清理前生成统一错误响应。
4. **“分布式追踪已经做完了吗？”** 没有。已完成 OTel SDK/OTLP 配置、FastAPI 入站自动埋点与 W3C 提取，并测试 Span 与日志同 trace ID。跨数据库、消息队列、工作流、模型和出站 HTTP 要随组件逐段验证。
5. **“为什么现在不接 Redis、LangGraph、Shopify？”** 当前底座先让配置、边界、错误契约、日志和链路可验证。下一阶段先做 PostgreSQL 业务状态机与事务，再做真实平台 I/O 和编排，避免用 AI 或分布式组件掩盖基础不可靠。
6. **“这个项目现在能放生产管真实商品吗？”** 不能。M0 无认证、租户隔离、持久化、审批、写入与对账，只是为这些能力提供工程底座。诚实说明边界比夸大完成度更重要。

## 下一步 M1 要能讲清楚什么

先理解任务和命令状态机、数据库唯一约束如何解决并发重复、业务状态/审计/Outbox 为什么必须同一事务提交、未知结果为什么不能自动重试。能指着测试解释这些之后，再进入 Shopify 与 LangGraph；届时我们已有的 request/trace 字段、异常脱敏、设置与质量门禁会直接承接新模块。
