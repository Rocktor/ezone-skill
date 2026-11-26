# EZone API 端点参考

## API 端点列表

| 功能 | 方法 | 端点 |
|------|------|------|
| 项目列表 | POST | `/v1/project/project/project/search?pageNumber=1&pageSize=50&scope=ROLE` |
| 搜索卡片(单项目) | POST | `/v1/project/project/card/searchByProject?projectId={id}&pageNumber=1&pageSize=100` |
| 搜索卡片(跨项目) | POST | `/v1/project/project/card/searchByMemberProject?pageNumber=1&pageSize=100` |
| 搜索Query示例 | GET | `/v1/project/project/card/searchQueryExamples` |
| 卡片详情 | GET | `/v1/project/project/card/{cardId}?projectId={id}` |
| 按序号获取卡片 | GET | `/v1/project/project/card/{projectKey}-{seqNum}` |
| 创建卡片 | POST | `/v1/project/project/card?projectId={id}` |
| 卡片事件历史 | GET | `/v1/project/project/card/{cardId}/event` |
| 项目Schema | GET | `/v1/project/project/project/{projectId}/schema` |
| 卡片审核记录 | GET | `/v1/project/project/card/{cardId}/approval` |
| 更新卡片状态 | PUT | `/v1/project/project/card/{cardId}/status?status={statusCode}` |
| 更新卡片字段 | PUT | `/v1/project/project/card/{cardId}/fields` |
| 更新单个字段 | PUT | `/v1/project/project/card/{cardId}/fields/{field}` |
| 发起状态审批 | POST | `/v1/project/project/card/{cardId}/status/approval?status={statusCode}` |
| 获取审批模版 | GET | `/v1/project/project/card/{cardId}/status/approvalTemplate?targetStatus={statusCode}` |
| 删除单卡片 | DELETE | `/v1/project/project/card/{cardId}?projectId={projectId}` |
| 批量删除卡片 | POST | `/v1/project/project/card/batch/delete?projectId={projectId}` |
| 查项目已关联仓库 | GET | `/v1/project/project/project/{projectId}/repo` |
| 查 ezCode 候选分支 | POST | `/v1/project/project/card/listBranches` |
| 绑定 ezCode 分支 | PUT | `/v1/project/project/card/{projectKey}-{seqNum}/bindCodeBranch` |
| 绑定 GitLab 分支 | PUT | `/v1/project/project/card/{projectKey}-{seqNum}/bindExterCodeTargets` |
| 查卡片关联分支 | GET | `/v1/project/project/card/{projectKey}-{seqNum}/relateCodeMsg?msgType=BRANCH` |

## 卡片请求体字段

```json
{
  "type": "task",           // 必填：卡片类型
  "title": "任务标题",       // 必填：标题
  "content": "任务描述",     // 可选：内容（支持 Markdown）
  "status": "open",         // 必填：状态
  "project_id": "xxx",      // 必填：项目ID
  "parent_id": "xxx",       // 可选：父卡片ID
  "owner_users": ["user1"], // 可选：负责人列表
  "start_date": "1700000000000",  // 可选：开始日期（毫秒时间戳）
  "end_date": "1700000000000",    // 可选：结束日期
  "estimate_workload": 8    // 可选：预估工时（小时）
}
```

## 创建成功响应

```json
{
  "code": 0,
  "data": {
    "id": "1154353601293869056",
    "projectId": "844795161124806656",
    "projectKey": "MojiWeather",
    "seqNum": "1617"
  }
}
```

## 常用项目

| 项目Key | 项目名称 | 项目ID |
|---------|---------|--------|
| MojiWeather | 墨迹天气主版 | 844795161124806656 |
| MojiWeatherLite | 墨迹天气极速版 | 844794697939509248 |
| MojiHM | 鸿蒙原生APP | 909688715303010304 |
| IPD | IPD | 1136898811098112000 |
| VIP | 墨迹会员业务 | 860012503123472384 |
| TobProject | TOB项目管理 | 991954924693643264 |

## 完整状态列表（国际化项目为例）

不同项目的状态列表不同，可通过 `get_project_schema(project_id)` 获取。

| 状态码 | 状态名 |
|--------|--------|
| `open` | 新建 |
| `custom_1` | MRD立项 |
| `custom_20` | MRD评审通过 |
| `custom_2` | 需求分析 |
| `custom_21` | 需求评审通过 |
| `custom_5` | 待开发 |
| `custom_6` | 技术分析 |
| `custom_7` | 技术评审通过 |
| `custom_8` | 开发中 |
| `custom_11` | 待测试 |
| `custom_13` | 测试中 |
| `custom_14` | 测试完成 |
| `custom_23` | 已完成 |
