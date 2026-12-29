# SellerFlow AI 学习计划与进度

这份计划记录“项目目前有什么、你学到了哪里、下一小步是什么”。新对话先读本页和 `AGENTS.md`，不要假设已经讲过的内容你都记住了。

## 我们的教学约定

- **默认用中文讲。** 代码名、命令、报错保持原文，再解释含义。
- **先找 Java 锚点，再讲 Python。** 优先对应到 Maven、Spring Boot、Spring MVC、Bean Validation、事务、JUnit、日志 MDC 等已有经验，然后指出类比在哪里不成立。
- **沿着一条真实路径学。** 每次只回答一个能运行、能观察的问题。例如“访问 `/health/live` 时执行了哪些代码”，而不是一次背完 FastAPI、Pydantic、OpenTelemetry 和 Docker。
- **每节课用同一节奏。** 一句学习目标 → Java 对照 → 具体文件和调用顺序 → 运行命令或测试 → 关键区别与权衡 → 1～2 个理解检查。答不清就只重讲那一点。
- **可以让我写代码，但你负责讲清设计。** 改代码前先解释为什么改、改哪一小块；改完说明改了哪些文件、怎么运行、预期结果和尚未验证的部分。
- **进度必须真实。** 下面“已讲解”和“已动手确认”分开记录；没有运行过的步骤不标完成。

## 现在的位置：M0 工程底座

目前只有项目地基、两个健康检查接口、日志/错误/追踪基础和测试。数据库、LangGraph、AI Agent、审批、Tool Gateway、Shopify 真实写入都还没有开始。不要急着背这些尚未出现的框架。

| 课次 | 只解决什么问题 | Java 对照起点 | 状态 |
| --- | --- | --- | --- |
| 第 0 课：先认清项目 | 之前做了什么，为什么只是地基 | 刚建好 Maven + Spring Boot 骨架，还没写业务 | 已在对话中说明；无需背细节 |
| 第 1 课：看懂工程结构 | Python 包、模块、配置、源码、测试与入口各在哪里 | Maven 标准目录、包、Controller、DTO、Filter、配置类 | 已讲解；见 `project-structure-zh-CN.md`，待检查理解 |
| 第 2 课：运行起来 | 怎么跑测试、启动服务、调用接口 | `mvn test`、启动 Spring Boot、访问健康检查 | 待你动手；命令见下方 |
| 第 3 课：启动时发生什么 | `create_app()` 如何组装应用，配置从哪来 | 启动类、配置类、`@ConfigurationProperties` | 未开始 |
| 第 4 课：一个请求的路径 | `/health/live` 如何经过框架、中间件并返回 | Spring MVC 的 Filter → DispatcherServlet → Controller | 未开始 |
| 第 5 课：测试怎么证明 | 一个 pytest 如何走 ASGI 应用并断言行为 | JUnit + MockMvc，测试替身与断言 | 未开始 |
| 第 6 课：日志、错误与追踪 | request ID 如何关联日志，为什么异常不能原样打日志，OTel 怎样进入日志 | SLF4J/MDC、`@ControllerAdvice`，以及无 Spring 自动注入的显式装配 | 未开始 |
| M1 开始前 | 状态机、数据库约束与事务，为什么重复请求只产生一个结果 | Java Enum/状态机、JPA、Flyway、`@Transactional`、唯一索引、乐观锁 | 待 M1 实现后按真实代码学习 |

## 第 2 课：先让它跑起来

这一课不要求看懂中间件。只确认三件事：测试能跑、服务能启动、浏览器能看到接口文档。

```powershell
uv run pytest -q
```

预期最后一行是 `21 passed`。类似运行现有 JUnit 测试，先确认环境没有坏。

```powershell
uv run sellerflow
```

浏览器打开 <http://127.0.0.1:8000/docs>，调用 `/health/live`，看到状态码 `200` 和类似下面的响应：

```json
{"status":"ok","service":"sellerflow-ai","version":"0.1.0"}
```

查看完在终端按 `Ctrl+C` 停止。这里的 `uv run` 大致等于“使用这个 Maven 项目自己的依赖环境执行命令”，不用系统的 Python 3.9。

**本课只需理解：** 目前只有一个能启动、能接受健康检查的空服务骨架；还没有商品评估或上架功能。

### 待确认

- [ ] 已运行 `uv run pytest -q`，看到 21 passed
- [ ] 已启动 `uv run sellerflow` 并打开 `/docs`
- [ ] 已调用 `/health/live` 并用 `Ctrl+C` 停止服务

完成后告诉我实际看到了什么；如果哪一步报错，保留原始错误文本，我们从那里继续。

## 第 2 课预习：不用背，先带着问题读

下一课只沿着“启动服务”读三个地方：

1. `src/sellerflow/__main__.py` 和 `cli.py`：`uv run sellerflow` 从哪里进入。
2. `src/sellerflow/main.py` 和 `app.py`：谁创建应用、安装路由、日志和追踪。
3. `src/sellerflow/config.py`：环境变量怎样变成类型安全的 `Settings`。

带着一个 Java 问题来：**如果把 `create_app()` 想成一个手写的 Spring 配置类，它从上到下注册了哪些东西？**

## 学习记录

| 日期 | 内容 | 是否已讲解 | 是否已动手确认 | 下一步 |
| --- | --- | --- | --- | --- |
| 2026-12-29 | 说明 M0 是工程地基，列出已有能力、未实现能力与四步学习顺序 | 是 | 待确认 | 先理解工程结构 |
| 2026-12-29 | 第 1 课：工程结构、源码包、Java 目录对照与三个入口文件 | 是 | 待回答两道理解题 | 复述结构后运行测试并打开 `/docs` |
