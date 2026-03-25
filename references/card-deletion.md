# 卡片删除功能

## 重要：软删除机制

EZone 使用**软删除**机制，删除后需要注意：

1. **幽灵记录问题**：删除后 API 仍会返回这些记录，但数据字段（如 `seq_num`、`title`）会变为 `None` 或空
2. **过滤有效卡片**：查询卡片时必须过滤掉 `seq_num` 为 `None` 的记录
3. **总数不准确**：API 返回的 `total` 可能包含已删除的记录数

## 查询有效卡片的正确方式

```python
result = api.search_cards(project_id="xxx", page=1, page_size=50)
items = result.get('data', {}).get('list', [])

# 只处理有 seq_num 的有效卡片
valid_cards = [item for item in items
               if item.get('card', {}).get('seq_num') is not None]
```

## 删除 API

```python
# 单个删除（推荐）
import requests
card_id = "1157325358376181760"
project_id = "1136898811098112000"
headers = {"access_token": token, "x-company-name": "moji", "Content-Type": "application/json"}
url = f"https://ezone.matrixback.com/v1/project/project/card/{card_id}?projectId={project_id}"
resp = requests.delete(url, headers=headers)

# 批量删除（注意：此接口在某些情况下可能返回 data:0）
result = api.delete_cards(card_ids)
```

## 删除注意事项

| 注意点 | 说明 |
|--------|------|
| 使用 DELETE 方法 | 单卡片删除推荐 `DELETE /v1/project/project/card/{cardId}?projectId={projectId}` |
| 批量删除限制 | `batch/delete` 接口在某些情况下可能不生效 |
| 必须带 projectId | 删除时必须在 URL 参数中携带 `projectId` |
| 软删除特性 | 删除后记录仍存在，只是数据被清空 |

## 批量清理示例

```python
import requests, time

def cleanup_project_cards(project_id, token):
    headers = {"access_token": token, "x-company-name": "moji", "Content-Type": "application/json"}
    deleted_count = 0
    while True:
        url = f"https://ezone.matrixback.com/v1/project/project/card/searchByProject?projectId={project_id}"
        resp = requests.post(url, headers=headers, json={
            "pageNumber": 1, "pageSize": 50,
            "fields": ["title", "seq_num"],
            "sorts": [{"field": "seq_num", "order": "desc"}]
        })
        items = resp.json().get('data', {}).get('list', [])
        valid_cards = [item for item in items if item.get('card', {}).get('seq_num') is not None]
        if not valid_cards:
            break
        for item in valid_cards:
            card_id = item.get('id')
            del_resp = requests.delete(
                f"https://ezone.matrixback.com/v1/project/project/card/{card_id}?projectId={project_id}",
                headers=headers)
            if del_resp.json().get('code') == 0:
                deleted_count += 1
            time.sleep(0.2)
    return deleted_count
```
