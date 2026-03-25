# 高级搜索与 Query Builder

## Query Builder（搜索过滤条件构造器）

所有 `query_*` 方法返回一个字典，放入 `queries` 列表中传给搜索方法。`queries` 列表中多个条件为**隐式 AND**（API 不支持显式 And/Or 嵌套）。

| 方法 | 说明 | 示例 |
|------|------|------|
| `query_eq(field, value)` | 精确匹配 | `query_eq("type", "story")` |
| `query_not_eq(field, value)` | 不等于 | `query_not_eq("status", "closed")` |
| `query_in(field, values)` | 多值匹配 | `query_in("create_user", ["a", "b"])` |
| `query_not_in(field, values)` | 多值排除 | `query_not_in("type", ["bug", "task"])` |
| `query_between(field, start, end)` | 范围 | `query_between("create_time", ts1, ts2)` |
| `query_gt/gte/lt/lte(field, value)` | 比较 | `query_gte("create_time", ts)` |
| `query_exist/not_exist(field)` | 存在性 | `query_exist("start_date")` |
| `query_contains(field, values)` | 包含文本 | `query_contains("title", "PRD 需求")` |
| `query_not_contains(field, values)` | 不包含 | `query_not_contains("title", "test")` |
| `query_keyword(values, fields)` | 关键词搜索 | `query_keyword("登录 注册", ["title"])` |

> **注意**：type 值全部是 **lowercase**（`eq`, `in`, `between` 等），不是 PascalCase。

## 搜索方法对比

| 方法 | 用途 | 分页 |
|------|------|------|
| `search_cards(project_id, queries=)` | 单项目搜索 | 手动翻页 |
| `search_cards_cross_project(queries=)` | 跨项目搜索 | 手动翻页 |
| `search_all_cards(queries=, cross_project=)` | 自动翻页（最多5000条） | 自动 |
| `search_cards_by_creators_and_time(...)` | 按创建者+时间一站式搜索 | 自动 |

## 搜索重要注意事项

1. **分页参数必须放在 query params 中**，不能放在请求体中（否则不生效，始终返回10条）
2. `searchByMemberProject` 无需 projectId，搜索用户有权限的所有项目
3. `search_all_cards` 自动过滤已删除的幽灵记录（`seq_num is None`）
4. 常用字段名：`type`, `status`, `create_user`, `create_time`, `owner_users`, `start_date`, `end_date`, `title`, `content`, `project_id`

## 搜索代码示例

```python
# 带过滤条件搜索（queries 数组为隐式 AND）
cards = api.search_cards(
    project_id="xxx",
    queries=[
        EZoneAPI.query_eq("type", "story"),
        EZoneAPI.query_in("create_user", ["user1", "user2"]),
        EZoneAPI.query_between("create_time", start_ts, end_ts),
    ]
)

# 跨项目搜索
cards = api.search_cards_cross_project(
    queries=[EZoneAPI.query_eq("type", "story")],
    page_size=100
)

# 自动翻页获取全部卡片
all_cards = api.search_all_cards(
    project_id="xxx",
    queries=[EZoneAPI.query_eq("type", "story")],
    cross_project=False,
    page_size=100,
    max_pages=50,
    filter_deleted=True
)

# 一站式便捷方法：按创建者+时间范围搜索
cards = api.search_cards_by_creators_and_time(
    creators=["yi.chen", "yanshuang.liu"],
    date_from="2026-01-31",
    date_to="2026-02-28",
    card_type="story",
    cross_project=True,
    time_field="create_time"
)
```

## 搜索对话示例

```
用户: 统计2月份各产品经理创建的PRD数量

助手: 我来搜索2月份产品经理在所有项目中创建的Story...

搜索结果（2026-01-31 ~ 02-28）:
| 创建者 | PRD数量 |
|--------|---------|
| yizhuo.liu | 8 |
| yi.chen | 4 |
| 合计 | 12 |
```
