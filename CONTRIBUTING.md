# 参与 SellerFlow AI 开发

感谢你愿意改进 SellerFlow AI。我们希望 `main` 始终可运行、可审查、可追溯，同时让每次改动保持小而清晰。除非特别说明，代码评审、提交说明、PR 和 Issue 默认使用中文；命令、代码标识符、协议名和 Conventional Commits 的类型前缀保留原文。

## 分支模型

采用短生命周期任务分支和 Pull Request，不设长期存在的 `develop`。人少时同时维护多条长期集成分支持会增加合并成本；等功能和发布节奏确实需要时再通过 ADR 引入发布分支。

| 分支 | 用途 | 规则 |
| --- | --- | --- |
| `main` | 稳定主干 | 受保护；只通过 PR 合并；必须通过 CI；禁止直接推送、强推和删除 |
| `feat/<主题>` | 新功能或纵向里程碑切片 | 从最新 `main` 创建，例如 `feat/m1-task-domain` |
| `fix/<主题>` | 修复缺陷 | 例如 `fix/duplicate-request-id` |
| `docs/<主题>` | 文档、ADR、学习资料 | 例如当前规范使用的 `docs/collaboration-workflow` |
| `test/<主题>`、`refactor/<主题>`、`chore/<主题>`、`ci/<主题>` | 测试、重构、工程杂务、流水线 | 仍按一个明确目标拆分 |

分支名使用小写英文字母、数字和连字符，便于命令行和 CI 使用；提交说明、PR 标题与正文使用中文。一个分支只解决一个问题，尽量在几天内合并，避免长期分叉。

## 日常工作流

```powershell
git switch main
git pull --ff-only
git switch -c feat/m1-task-domain

# 小步修改并验证
git add <修改的文件>
git commit
git push -u origin feat/m1-task-domain
```

随后在 GitHub 创建目标为 `main` 的 Pull Request，填写中文模板并等待必需检查通过。合并使用 **Squash and merge**，PR 标题会成为 `main` 上的最终提交说明，因此标题必须符合下面的中文提交格式。合并后删除远程和本地任务分支，下一次从最新 `main` 重新开始。

如果 `main` 已前进，先更新自己的分支并解决冲突，再请求评审：

```powershell
git fetch origin
git rebase origin/main
```

不要强推到 `main`。如果任务分支已经推送且你对其拥有独占控制权，确需改写历史时使用 `git push --force-with-lease`，不要使用无保护的 `--force`。

## 中文提交说明

标题采用 Conventional Commits：

```text
<type>(<scope>): <中文摘要>
```

- `type` 是工具约定的英文类型，必须保留，便于生成变更记录。
- `scope` 可选，表示受影响的模块或主题，例如 `api`、`domain`、`gateway`、`docs`、`协作`。
- 冒号后的摘要使用中文，直接说明做了什么，建议不超过 50 个汉字且不以句号结尾。
- 正文用中文说明“为什么改、改了什么、如何验证、有什么限制”，每行尽量不超过 72 个字符。

| 类型 | 含义 |
| --- | --- |
| `feat` | 新增用户可见或业务能力 |
| `fix` | 修复缺陷 |
| `docs` | 文档、ADR、注释和学习资料 |
| `test` | 增加或改进测试 |
| `refactor` | 不改变外部行为的重构 |
| `perf` | 性能改进 |
| `build` | 依赖、构建或打包变化 |
| `ci` | GitHub Actions 等自动化变化 |
| `chore` | 不改变业务行为的维护工作 |
| `revert` | 回退之前的提交 |

示例：

```text
feat(domain): 增加任务状态迁移与非法迁移校验

为什么：
外部更新可能重复投递，需要让领域层拒绝倒退和越权状态变化。

改动：
增加任务状态枚举、迁移表和数据库唯一约束。

验证：
uv run pytest tests/domain/test_task_state.py -q
```

破坏性变更在正文中用 `BREAKING CHANGE: 中文说明` 写清影响与迁移方式。仓库早期已有的英文提交已推送到公共历史，不通过改写历史来翻译；从协作规范生效起，新提交和 PR 一律使用中文说明。

仓库提供 `.gitmessage` 中文模板。新克隆后可执行一次：

```powershell
git config commit.template .gitmessage
```

## Pull Request 与评审

- 一个 PR 解决一个问题，尽量保持小；大型重构拆成可独立验证的步骤。
- PR 标题使用中文 Conventional Commits，例如 `fix(api): 修复超时异常未进入未知状态`。Squash 合并时它将成为主分支提交标题。
- 按 `.github/pull_request_template.md` 写清背景、改动、验证、风险和未验证部分；没有运行的检查写“未运行”及原因，不能勾选为通过。
- 作者不能批准自己的 PR。仓库目前只有一位维护者时，必需批准数暂为 0，但仍必须通过 PR、必需的 CI 和对话解决检查；出现第二位稳定维护者后，将必需批准数提高到至少 1。
- 评审者重点检查正确性与失败路径、外部副作用是否安全、幂等与事务边界、敏感数据、测试是否真的证明行为，以及文档是否与代码一致。评审意见用中文，作者逐条回应并解决对话。
- 紧急修复也不能直接推 `main`，使用更小的 `fix/<主题>` PR 加速处理。

## 合并前检查

本地至少运行：

```powershell
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
```

GitHub 上 `Python quality gates` 和 `Container build smoke check` 必须通过。涉及数据库、Redis、真实平台调用或容器运行时，还要写出实际验证环境与脱敏证据；不能用假实现测试声称完成了真实外部验证。

## 安全与文档

- 禁止提交 `.env`、Token、Cookie、客户或私有店铺数据，以及未脱敏的平台原始响应。发现安全问题不要公开贴出利用细节或有效凭据。
- 修改行为时同步更新架构、ADR、API、运行手册和中文学习资料；影响面试讲述或 Java 对照时更新 `docs/learning/`。
- 遵守 `AGENTS.md`。引入新依赖或基础设施前说明它消除了哪个具体风险、检查官方一手文档与许可证，并通过 `uv` 更新依赖和锁文件。
