# 第 1 课：用 Java 项目的眼光看 Python 工程结构

先不研究具体语法。理解 Python 项目的第一步，是分清“源码在哪里、配置在哪里、测试在哪里、工具生成的文件在哪里”。

## 一眼看全仓库

```text
D:\PyProject
├─ pyproject.toml              # 项目说明书：依赖、构建、脚本入口、工具配置
├─ uv.lock                     # uv 算出的精确依赖版本，机器生成，不手改
├─ src\sellerflow\              # 真正的 Python 源码
│  ├─ __init__.py              # 包标记和包版本
│  ├─ __main__.py              # 支持 python -m sellerflow
│  ├─ cli.py                   # sellerflow 命令的启动函数
│  ├─ main.py                  # 暴露给 Uvicorn 的 app 对象
│  ├─ app.py                   # 组装 FastAPI 应用，最重要的入口
│  ├─ config.py                # 类型化环境配置
│  ├─ api\                     # HTTP 接口层
│  │  ├─ routes\health.py      # 健康检查 Controller
│  │  ├─ schemas.py            # 对外响应 DTO
│  │  ├─ errors.py             # 全局异常映射
│  │  └─ middleware.py         # 请求 ID、访问日志、意外异常兜底
│  └─ observability\           # 可观测性基础组件
│     ├─ context.py            # 异步安全的关联字段上下文
│     ├─ logging.py            # 白名单 JSON 日志
│     └─ tracing.py            # OpenTelemetry 配置
├─ tests\                      # pytest 自动化测试
├─ docs\                       # 架构、ADR、运行手册、学习资料
├─ .agents\skills\             # 给编码 Agent 的项目工作规范
├─ .github\workflows\ci.yml    # GitHub Actions 持续集成
├─ Dockerfile / compose.yaml   # 容器构建与本地编排声明
└─ README.md / LICENSE         # 项目说明与 MIT 许可证
```

本地运行后还会看到 `.venv\`、`.uv-cache\`、`.uv-python\`、`var\`、`__pycache__\` 等目录。这些是环境、缓存或运行产物，已经被 `.gitignore` 排除，不属于要手写的项目源码。

## Python 的两个基本单位

- 一个 `.py` 文件就是一个**模块**，例如 `src/sellerflow/config.py` 对应导入路径 `sellerflow.config`。
- 带有 `__init__.py` 的目录是一个常规**包**，例如 `sellerflow.api`。包可以继续包含子包或模块。
- `src/` 本身不是包，它只是存放源码的根目录，类似 Maven 的 `src/main/java`。`src/sellerflow` 才是 Python 包。

Java 中常说“一个文件一个 public class”，Python 不要求这样。一个模块里可以直接写函数，也可以写类。本项目的 `health.py`、`app.py`、`logging.py` 主要是模块级函数，不一定需要造一个 `HealthController` 类。装饰器 `@router.get(...)` 形式上有点像 Java 注解，但它是在运行时包装或注册函数的普通 Python 语法，并不是 JVM 注解。

## Java 与 SellerFlow 目录对照

| Java / Spring 项目 | SellerFlow 当前对应物 | 职责 |
| --- | --- | --- |
| Maven 项目根目录 | `D:\PyProject` | 工程、配置、文档、工具链都从这里开始 |
| `pom.xml` | `pyproject.toml` | 声明依赖、构建后端、脚本入口以及 Ruff/Pyright/pytest 配置 |
| Maven 实际解析的依赖 | `uv.lock` + `.venv\` | 锁文件记录精确版本；`.venv` 是安装后的本地隔离环境 |
| `src/main/java` | `src/sellerflow` | 运行时代码 |
| `src/test/java` | `tests` | 自动化测试 |
| `com.example.controller` | `sellerflow.api.routes` | HTTP 接口层 |
| `@RestController` | `api/routes/health.py` | 对外暴露健康检查路由 |
| Response DTO | `api/schemas.py` | 用 Pydantic 定义对外响应结构 |
| `@ControllerAdvice` | `api/errors.py` | 把异常映射成统一错误信封 |
| Servlet Filter | `api/middleware.py` | 在请求前后处理关联 ID、日志和兜底错误 |
| Spring 配置类 | `app.py` 的 `create_app()` | 显式组装配置、路由、异常处理、中间件和追踪 |
| `@ConfigurationProperties` | `config.py` 的 `Settings` | 从环境变量读取并校验配置 |
| 公共日志/监控拦截器 | `observability/` | 为整个服务提供可复用的关联、日志和链路能力 |
| `target/` | `dist/`、`build/`、`__pycache__/` | 构建或运行生成物，不手改 |

这张表是理解用的类比。FastAPI 不是 Spring 容器，`create_app()` 不扫描注解，而是普通函数按顺序显式注册对象。

## 三个名字很像的入口文件

```text
uv run sellerflow
        │
        ▼
   cli.py: main()               # 读取配置并启动 Uvicorn
        │
        ▼
 Uvicorn 导入 sellerflow.main:app
        │
        ▼
   main.py: app = create_app()
        │
        ▼
   app.py: 创建 FastAPI 并装配路由、错误处理、日志与追踪
```

- `__main__.py`：让 `uv run python -m sellerflow` 可以执行，它只是把调用转给 `cli.main()`。
- `cli.py`：类似一个很薄的启动脚本，调用 `uvicorn.run("sellerflow.main:app", ...)`。
- `main.py`：只暴露 ASGI 对象 `app`，供 Uvicorn 或容器加载。
- `app.py`：真正知道“整个应用由哪些组件组成”的组合根。

## 代码之间的依赖方向

```text
cli.py / main.py
       │
       ▼
    app.py  ───────────────► config.py
       │
       ├──────────────► api/routes/health.py ──► api/schemas.py
       ├──────────────► api/errors.py
       ├──────────────► api/middleware.py ──► observability/context.py
       └──────────────► observability/logging.py、tracing.py

tests/ 从外部调用并验证以上代码，不被运行时代码反向依赖。
```

`api/` 和 `observability/` 是当前仅有的两个子包，因为 M0 只有 HTTP 基础和可观测性基础。现在没有 `service/`、`repository/`、`domain/` 或 `models/`，因为还没有业务可分层。到 M1 出现状态机、数据库和事务时再增加对应边界，避免先造一堆空目录。

## 第一次阅读的顺序

1. `app.py`：先知道应用是由哪些部分装的。
2. `api/routes/health.py`：看一个最小接口如何声明和返回。
3. `config.py`：看配置怎么进入应用。
4. `tests/test_health.py`：看如何不启动真实端口就调用应用并断言结果。

暂时不需要背装饰器、Pydantic 泛型或 OpenTelemetry API，下一课再沿着入口逐行看。

## 理解检查

1. 如果把 `api/routes/health.py` 放回 Spring 项目，它最接近哪一层？
2. `.venv` 和 `uv.lock` 都能描述依赖，为什么一个提交、一个不提交？
