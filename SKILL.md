---
name: ezone-skill
description: >-
  Use when the user wants to create, edit, search, or delete cards in EZone
  (简单云) project management system; change card status with approval workflows;
  query card event history or approval records; search cards by creator, time
  range, type, or keyword across projects; batch create cards from PRDs;
  upload attachments, bind existing ezCode or GitLab branches to cards, or query
  a card's linked branches. Use this skill whenever the user mentions
  ezone, 简单云, 建卡, 扭转状态, 卡片, or any task related to the company's
  project management system, even if they don't explicitly say "EZone".
metadata:
  version: "2.4.0"
---

# EZone 卡片管理 Skill

## 触发条件

- 创建/编辑/删除 EZone 卡片（建卡、批量建卡）
- 扭转卡片状态（状态改为、转为待开发、转为开发中）
- 搜索/统计卡片（按创建者、时间范围、类型、关键词、跨项目）
- 查询审核记录、审批流程、状态变更历史
- 上传附件到卡片
- 绑定已有分支到卡片，查询卡片关联的代码分支

## 首次使用配置

从当前 Skill 目录加载 `ezone_api.py`，执行操作前先检查 Token。以下命令在该目录运行。

```python
from ezone_api import EZoneAPI, get_token

try:
    token = get_token()
    api = EZoneAPI(token=token)
except ValueError:
    # Token 未配置，引导用户：
    # 1. 打开 https://ezone.matrixback.com → 个人设置 → 访问令牌
    # 2. 创建令牌，权限勾选「项目管理 → 读写」
    # 3. 用户把 Token 发过来后保存到 ~/.ezone_token
    pass
```

Token 按优先级读取：环境变量 `EZONE_TOKEN` → `~/.ezone_token` → `.ezone_token`

## 快速决策矩阵

| 我想做什么 | 用什么方法 | 备注 |
|-----------|-----------|------|
| 按Key查卡片 | `api.get_card_by_key("MojiWeather", 807)` | 返回卡片详情 |
| 搜索卡片 | `api.search_cards(project_id, queries=[...])` | 单项目搜索 |
| 跨项目搜索 | `api.search_cards_cross_project(queries=[...])` | 搜索所有有权限的项目 |
| 按创建者+时间搜索 | `api.search_cards_by_creators_and_time(...)` | 一站式便捷方法 |
| 自动翻页全量搜索 | `api.search_all_cards(...)` | 最多5000条 |
| 创建卡片 | `api.create_card(project_id, "task", "标题", "内容")` | 也有 create_story/task/bug |
| 批量创建 | `api.batch_create_cards(project_id, cards_list)` | - |
| 更新卡片字段 | `api.update_card_fields(card_id, {...})` | 时间、负责人等 |
| 更新卡片正文 | `api.update_card_content(card_id, content)` | 改正文用这个。网页编辑器点「编辑」会用服务器上的旧草稿盖住正文；本方法改完正文后默认删掉草稿，`draft="sync"` 改为把草稿写成同样内容，`draft="keep"` 不动草稿 |
| 扭转状态（智能） | `api.change_card_status(card_id, status, approver)` | 自动处理审批流 |
| 查审核记录 | `api.get_card_approval_summary(card_id)` | 格式化摘要 |
| 查状态历史 | `api.get_card_status_history(card_id, project_id)` | 格式化时间线 |
| 查项目状态列表 | `api.get_project_schema(project_id)` | 获取该项目所有状态码 |
| 上传附件 | `api.upload_attachment(card_id, file_path)` | - |
| 查项目已关联仓库 | `api.list_project_code_repos(project_id)` | 定位 ezCode 或 GitLab 仓库 |
| 绑定已有分支 | `api.bind_code_branch(...)` / `api.bind_external_code_branch(...)` | ezCode / GitLab，先核对目标再绑定 |
| 查卡片关联分支 | `api.get_related_code(project_key, seq_num, msg_type="BRANCH")` | 绑定前后独立读取 |
| 删除卡片 | `api.delete_cards(card_ids)` | 软删除，详见 references/ |

## 支持的卡片类型

| 类型 | 代码 | 类型 | 代码 |
|------|------|------|------|
| Task | `task` | 前端Task | `custom_3` |
| Story | `story` | 后端Task | `custom_4` |
| Bug | `bug` | 线上Bug | `custom_1` |
| Feature | `feature` | 线下Bug | `custom_2` |
| Epic | `epic` | 子任务 | `transaction` |

## 基本状态

| 状态 | 代码 | 说明 |
|------|------|------|
| 待处理 | `open` | 新建状态 |
| 进行中 | `processing` | 正在处理 |
| 已完成 | `closed` | 已关闭 |

不同项目有不同的自定义状态，用 `api.get_project_schema(project_id)` 获取完整列表。详见 `references/api-reference.md`。

## 常用项目

| 项目Key | 项目名称 | 项目ID |
|---------|---------|--------|
| MojiWeather | 墨迹天气主版 | 844795161124806656 |
| MojiWeatherLite | 极速版 | 844794697939509248 |
| MojiHM | 鸿蒙原生APP | 909688715303010304 |
| IPD | IPD | 1136898811098112000 |

## 状态扭转工作流（核心功能）

当用户要求扭转卡片状态时，严格按以下流程执行：

### 1. 获取卡片信息

```python
card_resp = api.get_card_by_key('MojiWeather', 807)
card = card_resp['data']['card']
card_id = card_resp['data']['id']
```

### 2. 列出确认项（必须等用户确认后再执行）

```
请确认以下信息，有需要修改的直接说：

- 卡片：MojiWeather-807「标题」
- 当前状态：新建
- 目标状态：待开发
- 开始时间：2026-03-25（今天）
- 结束时间：请提供
- 审批人：tongkai.zhao（Kevin）
- 产品负责人：yizhuo.liu
- 技术负责人：请提供

确认无误后我来执行。
```

**必须等用户确认后再执行，不要自动执行。**

### 3. 执行状态扭转

```python
# 先填充必填字段
api.update_card_fields(card_id, {
    "start_date": EZoneAPI.date_to_timestamp("2026-03-25"),
    "end_date": EZoneAPI.date_to_timestamp("2026-03-31"),
    "custom_1_keyword": ["yizhuo.liu"],      # 产品负责人
    "custom_2_keyword": ["tech.lead"],       # 技术负责人
})

# 再扭转状态（自动处理审批流）
result = api.change_card_status(
    card_id=card_id,
    status="custom_5",
    approver_usernames=["tongkai.zhao"]
)
```

### 4. 返回结果

```
操作完成：
- 字段更新：开始 2026-03-25，结束 2026-03-31
- 状态扭转：新建 → 待开发，审批已提交（审批人：tongkai.zhao）
- 链接：https://ezone.matrixback.com/project/{projectKey}/cardDetail/{cardId}

记得在简单云评论区上传评审截图哦~
```

**每次状态扭转完成后，必须提醒用户上传评审截图。**

### 状态扭转错误码

| 错误码 | 含义 | 处理 |
|--------|------|------|
| 5010 | 缺少必填字段 | 先补充字段再扭转 |
| 5011 | 需要走审批流 | `change_card_status()` 自动处理 |
| 5013 | 审批中 | 需等待或取消现有审批 |

## 卡片创建

```python
# 基本创建
result = api.create_card(
    project_id="844795161124806656",
    card_type="task",
    title="任务标题",
    content="任务描述（支持 Markdown）",
    status="open",
    parent_id=None,
    owner_users=["username"],
    estimate_workload=8
)
# 返回: {"code": 0, "data": {"id": "...", "projectKey": "...", "seqNum": "..."}}

# 快捷方法
api.create_story(project_id, title, content)
api.create_task(project_id, title, content, parent_id=None)
api.create_bug(project_id, title, content)

# 批量创建
api.batch_create_cards(project_id, cards_list)
```

创建成功后返回卡片链接：`https://ezone.matrixback.com/project/{projectKey}/cardDetail/{cardId}`

## 搜索卡片

基本搜索和高级 Query Builder 用法。详细的 query 构造器语法见 `references/search-and-query.md`。

```python
# 简单搜索
cards = api.search_cards(project_id="xxx", page=1, page_size=20)

# 带过滤条件（queries 为隐式 AND）
cards = api.search_cards(
    project_id="xxx",
    queries=[
        EZoneAPI.query_eq("type", "story"),
        EZoneAPI.query_in("create_user", ["yi.chen", "yizhuo.liu"]),
        EZoneAPI.query_between("create_time", start_ts, end_ts),
    ]
)

# 一站式按创建者+时间搜索（推荐）
cards = api.search_cards_by_creators_and_time(
    creators=["yi.chen"], date_from="2026-01-01", date_to="2026-03-25",
    card_type="story", cross_project=True
)
```

## 卡片绑定已有分支

读取 [分支关联用法](references/branch-binding.md)，按卡片 `项目Key-序号`、仓库和完整分支名定位目标。写入前读取卡片与现有关联，已有同一关联时返回核对结果。绑定后重新读取关联代码，核对仓库和分支。只查询时调用读取方法。

## 编辑策略

### 绝对禁止
- **不要在用户未确认前执行状态扭转**
- **不要猜测审批人**，默认 `tongkai.zhao`，但必须让用户确认

### 日期工具
```python
ts = EZoneAPI.date_to_timestamp("2026-03-25")          # -> "1774396800000"
ts = EZoneAPI.date_to_timestamp("2026-03-25 10:00:00")  # 支持带时间
```

## 参考文档目录

| 文件 | 内容 | 何时阅读 |
|------|------|----------|
| `references/search-and-query.md` | Query Builder 完整语法、搜索方法对比 | 需要高级搜索、跨项目搜索时 |
| `references/approval-and-history.md` | BPM 审批记录、事件历史 | 查审核记录、状态变更历史时 |
| `references/card-deletion.md` | 删除操作、幽灵记录、批量清理 | 需要删除卡片时 |
| `references/branch-binding.md` | ezCode 和 GitLab 的绑定参数及读回 | 绑定已有分支或查询卡片分支时 |
| `references/api-reference.md` | API 端点列表、字段说明、项目状态映射 | 需要底层 API 细节时 |

## 依赖

```bash
pip install requests
```
