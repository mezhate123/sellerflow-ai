---
name: python-service-bootstrap
description: 引导或修改 SellerFlow 的 Python 服务底座，包括 uv 依赖、类型化配置、FastAPI 装配、错误契约、结构化日志、包结构和质量门禁。适用于工程基础变更；领域工作流或外部写入请分别使用对应技能。
---

# Python 服务工程底座

让底座保持简单、类型明确、可复现，并能用 Java 后端工程师熟悉的语言解释清楚。

## 先确认基线

1. 阅读 `AGENTS.md`、`pyproject.toml`、`src/sellerflow/app.py` 和相关文档，先确认目前已经安装了什么。M0 刻意不包含 ORM、消息代理或工作流运行时。
2. 环境可用时，修改前先运行 `uv run ruff format --check .`、`uv run ruff check .`、`uv run pyright` 和 `uv run pytest`。
3. 新增依赖前，确认官方包、一手文档、Python 3.12 兼容性和许可证。通过 `uv add` 或合适的依赖组修改依赖，并提交生成的 `uv.lock`；禁止手动编辑锁文件。

## 项目约定

- `pyproject.toml` 约等于 Maven 的 `pom.xml`，表达项目元数据和依赖意图；`uv.lock` 是精确解析结果，`.venv` 是本地可丢弃产物。构建后端是 `hatchling`，打包 `src/sellerflow`。
- `sellerflow.app.create_app(settings)` 是应用组合根，类似一个显式手写的 Spring 配置类。测试传入明确的 `Settings` 并关闭 OTLP 导出；`sellerflow.main:app` 只是进程入口。
- `Settings` 使用 `SELLERFLOW_` 环境变量和 Pydantic v2 校验，类似 `@ConfigurationProperties`。真实集成需要密钥时使用 `SecretStr` 并由密钥源提供，绝不能有真实默认值，也不能出现在 `repr`、日志、OpenAPI 或文档里。
- 路由只做校验和委派。领域行为放在领域层或应用层，不要塞进 FastAPI 处理函数。抛出具名应用异常，在一个位置映射为统一错误响应。
- 对外错误格式是 `{"error": {"code", "message", "request_id"}}`。不要把被拒绝的输入、堆栈或适配器异常原文回传给调用方。
- `bind_log_context` 在异步任务之间隔离上下文并返回 token，必须在 `finally` 中重置。JSON Formatter 只输出固定字段和白名单扩展字段，绝不能开启任意 `extra` 序列化。
- 使用 Python 3.12+ 语法和完整类型标注。Pydantic 在边界校验外部数据，静态类型描述内部代码；Ruff 格式化/Lint 与 Pyright 都是必须通过的门禁。

## 验证命令

```powershell
uv sync --all-groups
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
uv run sellerflow
```

调用 `GET http://127.0.0.1:8000/health/live` 并检查一条 JSON 日志。M0 支持的终端入口是 `sellerflow`，也可以使用 `uv run python -m sellerflow`。

## 检查清单

- [ ] 锁文件与项目元数据一致，包版本只有一个来源。
- [ ] 新配置有安全默认值，或者会在启动时清晰失败。
- [ ] 新行为和失败路径通过公开边界测试，断言可观察结果。
- [ ] 已检查错误响应和日志不会意外泄露敏感数据。
- [ ] README 或运行手册里的命令经过实际执行，或者明确标为未验证。
- [ ] 生成缓存、`.env`、原始证据或 IDE 状态没有被暂存。
