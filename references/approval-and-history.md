# 审核记录与事件历史

## 卡片审核记录（BPM审批流程）

查询卡片的审批流程记录，包括：
- 审批流程名称和状态（FINISHED/PROCESSING/REJECTED）
- 各审批阶段的审核人、审核结果、审核意见
- 待审核人信息、抄送记录

### API 使用

```python
# 获取原始审核记录
approval_resp = api.get_card_approval(card_id="1180788304141967360")

# 获取格式化的审核摘要（推荐）
summary = api.get_card_approval_summary(card_id="1180788304141967360")
```

### 格式化摘要返回结构

`get_card_approval_summary()` 返回：

```python
[
    {
        "flow_name": "MM转IPD",
        "flow_status": "FINISHED",        # FINISHED/PROCESSING/REJECTED
        "applicant": "kaiwen.wei",
        "create_time": "2026-02-10 09:28:09",
        "from_status_name": "新建",
        "to_status_name": "概念期",
        "stages": [
            {
                "name": "申请进概念期",
                "status": "FINISHED",
                "records": [{"user": "xiaoxiao.liu", "result": "APPROVAL", "reason": "已评审通过", "type": "APPROVAL", "time": "..."}]
            }
        ]
    }
]
```

### 审批状态说明

| status | 说明 |
|--------|------|
| FINISHED | 审批已完成（通过） |
| PROCESSING | 审批进行中（等待审核） |
| REJECTED | 审批被拒绝 |
| CREATE | 创建阶段 |

### 审批记录类型说明

| recordType | result | 说明 |
|------------|--------|------|
| APPROVAL | CREATE | 发起审批 |
| APPROVAL | APPROVAL | 审批通过 |
| APPROVAL | REJECT | 审批拒绝 |
| COPY | - | 抄送通知 |

## 卡片事件历史（状态变更追踪）

查询卡片的完整事件历史，包括创建、状态变更、附件添加等。

### API 使用

```python
# 获取原始事件历史
events = api.get_card_events(card_id="1054283723845951488")

# 获取格式化的状态变更历史（推荐）
history = api.get_card_status_history(
    card_id="1054283723845951488",
    project_id="844795161124806656"  # 可选，提供后会解析状态名称
)

# 获取项目的状态映射
schema = api.get_project_schema(project_id="844795161124806656")

# 根据项目Key和卡片序号获取卡片
card = api.get_card_by_key(project_key="MojiWeather", seq_num=236)
```

### 状态变更历史返回格式

`get_card_status_history()` 返回：

```python
[
    {
        "date": "2025-03-30 10:15:00",
        "user": "lingling.zhu",
        "action": "创建卡片",
        "from_status": None,
        "to_status": "open",
        "from_name": None,
        "to_name": "新建"
    },
    {
        "date": "2025-04-09 14:30:00",
        "user": "lingling.zhu",
        "action": "状态变更",
        "from_status": "open",
        "to_status": "custom_5",
        "from_name": "新建",
        "to_name": "待开发"
    }
]
```

### 事件类型说明

| eventType | 说明 |
|-----------|------|
| CREATE | 卡片创建 |
| UPDATE | 卡片更新（包含状态变更） |
| ADD_ATTACHMENT | 添加附件 |
