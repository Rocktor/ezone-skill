# 更新日志

## 2.4.0

- 新增 `update_card_content(card_id, content, draft="delete")`：更新卡片正文并同时处理正文草稿。网页编辑器点「编辑」时会先读服务器上的草稿，有草稿就用它盖住正文，所以只改正文的话，一编辑旧内容又回来。默认改完正文后删掉草稿；`draft="sync"` 把草稿写成同样内容；`draft="keep"` 不动草稿。
- 新增 `get_card_content_draft`、`save_card_content_draft`、`delete_card_content_draft`，单独读、写、删正文草稿。
- 草稿接口（`/v1/project/project/card/{id}/cardContent/draft`）不在官方接口文档里，取自网页前端代码。本版只做了模拟请求的单元测试，发布时还没有用可写令牌在线上实测；草稿是否按账号各存一份也未确认。

## 2.3.0

- 支持把已有 ezCode 或 GitLab 分支绑定到 EZone 卡片。GitLab 支持完整分支名，包括含 `/` 的名称。
- 支持查询项目已关联的代码仓库和 ezCode 候选分支。候选查询支持分页和按名称筛选。
- 支持读取卡片已关联的分支，用于绑定前去重和绑定后核对仓库与分支名。
- 修复未指定筛选词时的候选分支查询。客户端会按线上接口要求发送空查询词。

操作步骤和参数见 [卡片绑定已有分支](references/branch-binding.md)。
