---
name: observability-and-testing
description: 增加或验证 SellerFlow 在 API、工作流、Worker、Agent、连接器与 Webhook 之间的关联、OpenTelemetry 链路、日志、指标和测试。适用于修改可观测性或用确定性测试证明行为与故障；不用于无关的界面文案调整。
---

# 可观测性测试

日志解释离散事件，指标汇总健康状态，链路追踪一次跨进程执行，审计记录持久的业务证据。四类职责必须保持分离。

## 当前实现（M0）

- `observability/context.py` 用 `ContextVar` 保存白名单关联字段。绑定会返回 token，必须在 `finally` 中重置，防止上下文泄漏到其他异步任务。
- `observability/logging.py` 在 `sellerflow` Logger 上安装一个 JSON 或控制台 Handler。JSON 固定包含时间、级别、Logger、事件、trace/span ID，以及 request/workflow/tenant/job/connector 字段，只序列化白名单扩展字段。
- `api/middleware.py` 接收长度和字符受控的安全 `X-Request-ID`，没有或无效时生成 32 位十六进制 ID；它在响应中回显该 ID，记录完成日志，并把未处理异常转换成统一 500 响应，因此错误响应仍有关联 ID。
- 错误日志只包含异常类型和文件/行号/函数名等栈帧位置，刻意不包含异常消息和源码行，因为它们可能带有敏感值。
- `observability/tracing.py` 配置带资源属性的 OTel SDK `TracerProvider` 和 OTLP/HTTP 导出器。FastAPI 自动埋点在关联中间件之后加入，因此请求日志能看到活动的服务端 Span。测试通过显式入口注入内存导出器；普通测试关闭网络导出。
- 已验证的测试会发送 W3C `traceparent`，断言导出的 OTel 服务端 Span 与 JSON 请求日志拥有相同 trace ID。这只证明入站提取；SQLAlchemy、Outbox、Celery、LangGraph、LLM 和出站 httpx 的传播要随对应组件一起实现和验证。

## 增加埋点

1. 优先使用官方或 OpenTelemetry 提供的库埋点。对业务节点、策略决策、幂等命令、对账和 Agent 调用增加 Span，名称保持稳定且低基数，属性遵循 `docs/architecture.md`。
2. 把链路上下文注入消息头和出站 HTTP；在 Worker/回调入口提取并绑定到本次操作。远程缺少上下文时不能让业务停止工作。
3. 可以记录模型提供方与名称、Prompt 版本、Token 用量、预估费用、耗时、重试次数、结果分类，以及安全的命令/回执 ID。不得记录 API Key、Authorization、原始 Prompt、原始商品载荷或无限制的平台错误体。
4. 只有能支持明确决策时才增加 Counter/Histogram。候选包括 HTTP 请求、工作流结果和耗时、Agent Schema 失败、策略拒绝、命令结果、对账时长和 Outbox 延迟；等实际发射器出现后再加指标。
5. 通过标准 Endpoint/Header 配置保持 OTLP 中立。Jaeger 只是本地查看器，不是运行时依赖。以后如接入 LangSmith，也只能是可选调试与评测能力，核心正确性和自托管不能依赖它。

## 测试实践

- 使用 `httpx.AsyncClient` 和 `ASGITransport`；需要验证生命周期时显式进入 `app.router.lifespan_context(app)`。项目使用有类型的 httpx ASGI 测试，不走已弃用的同步兼容路径。
- 单元测试使用假实现和确定性时间/ID。通过显式入口注入导出器、时钟、随机源、提供方客户端和故障计划。
- 断言可观察的不变量，不锁死私有调用序列：副作用恰好一次、trace ID 保持、响应无密钥、错误信封正确或状态迁移精确。
- 组件存在后要用真实 PostgreSQL/Redis 做集成测试；内存替身无法证明真实检查点恢复、事务隔离或 Broker 重投递。

## 命令与检查清单

```powershell
uv run pytest
uv run ruff check .
uv run pyright
```

- [ ] 每个新的跨边界操作都有关联信息和清晰的结果分类。
- [ ] 遥测 Schema 使用白名单，不含密钥或无界数据。
- [ ] 依赖失败有确定性测试覆盖，并有安全的停止规则。
- [ ] 明确区分本地已验证行为和依赖 Docker 或真实平台的行为。
