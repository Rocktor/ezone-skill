# EZone 卡片绑定已有分支

## 定位目标和现有关联

1. 用 `api.get_card_by_key(project_key, seq_num)` 读取卡片，核对标题和卡片编号，记录卡片 ID 和项目 ID。
2. 用 `api.list_project_code_repos(project_id)` 按仓库完整路径定位项目已关联的仓库。ezCode 取代码库 ID，再用 `api.list_code_branches(repo_id, query=branch_name)` 查询候选，从 `data.results[].name` 按完整名称匹配，必要时翻页。GitLab 从返回的 `data.EXTER.list` 取匹配仓库的 `exterSystemType`、`exterSystemId` 和 `exterSystemResourceId`，最后一项是传给方法的 `repo_id`。在该 GitLab 仓库的分支列表核实完整分支名，保留名称中的 `/`。
3. 用 `api.get_related_code(project_key, seq_num, msg_type="BRANCH")` 读取当前关联。GitLab 额外传 `with_external_reference_values=True`。发现同一仓库的同一分支已关联时，直接返回已有结果。目标定位或回读失败时，先查清原因再绑定。

以下示例用 `Demo-42` 和示例 ID。执行前用已核实的值替换。

## 绑定 ezCode 分支

```python
from ezone_api import EZoneAPI, get_token

api = EZoneAPI(token=get_token())
result = api.bind_code_branch(
    "Demo", 42,
    project_id="844795161124806656",
    repo_id="9007199254740993",
    relate_key="feature/demo-42",
)
```

`project_id` 和 `repo_id` 接受整数或十进制字符串，客户端按 int64 发送。`relate_key` 填已核对的分支引用，客户端固定传 `refType=BRANCH`。

## 绑定 GitLab 分支

```python
from ezone_api import EZoneAPI, get_token

api = EZoneAPI(token=get_token())
result = api.bind_external_code_branch(
    "Demo", 42,
    external_system_type="GITLAB_PRIVATE",
    external_system_id="0",
    repo_id="321",
    branch_name="feature/demo-42",
)
```

外部系统类型使用 `GITLAB_PRIVATE` 或 `GITLAB_PUBLIC`。客户端调用 EZone 当前页面使用的 `bindExterCodeTargets` 接口，将完整分支名用作 `exterSystemResourceId`，资源类型固定为 `BRANCH`。系统 ID 以目标集成的实际值为准。

## 验证结果

绑定返回 `code=0` 后，按步骤 3 再读一次。ezCode 在 `data.EZCODE` 中核对 `repoId` 和 `resources[].name`，跳过 `deleted: true` 的分支。GitLab 在 `data.EXTEND.data.list` 中核对外部系统、`exterSystemResourceGroupId` 对应的仓库 ID 和 `exterSystemResourceId` 对应的分支名，也可用 `data.EXTEND.data.refs` 核对仓库详情。确认后返回卡片编号、仓库和分支名。若写入响应超时，先回读再判断是否需要重试。回读失败或目标关联未出现时，记录具体响应和核对结果。

接口名称和实现状态见 [代码分支关联 API](../api_summaries/code-branch.md)。
