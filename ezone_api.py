#!/usr/bin/env python3
"""
EZone (简单云) API 工具
用于自动化在简单云项目管理系统中创建卡片

使用方法:
    from ezone_api import EZoneAPI

    api = EZoneAPI(token="your_token")

    # 获取项目列表
    projects = api.list_projects()

    # 创建卡片
    card = api.create_card(
        project_id="844795161124806656",
        card_type="task",
        title="任务标题",
        content="任务描述"
    )
"""

import os
import requests
import json
from typing import Optional, List, Dict, Any, Union
from pathlib import Path
from urllib.parse import quote


class EZoneAPI:
    """EZone API 客户端"""

    BASE_URL = "https://ezone.matrixback.com"

    # 卡片类型映射
    CARD_TYPES = {
        "project": "项目",
        "epic": "Epic",
        "feature": "Feature",
        "story": "Story",
        "task": "Task",
        "bug": "Bug",
        "custom_3": "前端task",
        "custom_4": "后端task",
        "custom_1": "线上bug",
        "custom_2": "线下bug",
        "transaction": "子任务"
    }

    # 卡片状态
    CARD_STATUS = {
        "open": "待处理",
        "processing": "进行中",
        "closed": "已完成"
    }

    def __init__(self, token: str, company_name: str = "moji",
                 default_owner: str = None):
        """
        初始化 EZone API 客户端

        Args:
            token: 访问令牌 (从个人设置页面获取)
            company_name: 公司名称，默认 "moji"
            default_owner: 默认负责人用户名（可选，不设置则使用系统用户名）
        """
        self.token = token
        self.company_name = company_name
        self.default_owner = default_owner
        self.headers = {
            "access_token": token,
            "x-company-name": company_name,
            "Content-Type": "application/json"
        }

    def _request(self, method: str, endpoint: str, params: Dict = None,
                 json_data: Dict = None) -> Dict:
        """发送 API 请求"""
        url = f"{self.BASE_URL}{endpoint}"

        try:
            resp = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                params=params,
                json=json_data,
                timeout=30
            )

            if resp.status_code in [200, 201]:
                return resp.json()
            else:
                return {
                    "code": resp.status_code,
                    "message": f"HTTP {resp.status_code}: {resp.text}"
                }
        except Exception as e:
            return {"code": -1, "message": str(e)}

    def get_current_user(self) -> str:
        """
        获取当前用户名

        优先级：
        1. 初始化时设置的 default_owner
        2. 操作系统用户名（通过 getpass.getuser()）

        Returns:
            当前用户名
        """
        # 如果设置了默认负责人，直接返回
        if self.default_owner:
            return self.default_owner

        # 使用操作系统用户名
        import getpass
        return getpass.getuser()

    def list_projects(self, page: int = 1, page_size: int = 50,
                      scope: str = "ROLE") -> Dict:
        """
        获取项目列表

        Args:
            page: 页码
            page_size: 每页数量
            scope: 范围，ROLE 表示有角色的项目

        Returns:
            项目列表响应
        """
        return self._request(
            "POST",
            "/v1/project/project/project/search",
            params={"pageNumber": page, "pageSize": page_size, "scope": scope},
            json_data={}
        )

    def get_project_by_key(self, project_key: str) -> Optional[Dict]:
        """
        根据项目 Key 获取项目信息

        Args:
            project_key: 项目 Key (如 "MojiWeather")

        Returns:
            项目信息或 None
        """
        result = self.list_projects(page_size=100)
        if result.get("code") == 0:
            # data 可能是列表或字典
            project_list = result.get("data", [])
            if isinstance(project_list, dict):
                project_list = project_list.get("list", [])
            for project in project_list:
                if project.get("key") == project_key:
                    return project
        return None

    def search_cards(self, project_id: str, page: int = 1,
                     page_size: int = 20, sort_by: str = "last_modify_time",
                     sort_order: str = "desc", fields: List[str] = None,
                     queries: List[Dict] = None) -> Dict:
        """
        搜索项目中的卡片

        Args:
            project_id: 项目 ID
            page: 页码
            page_size: 每页数量
            sort_by: 排序字段 (last_modify_time, create_time, seq_num 等)
            sort_order: 排序方向 (desc 降序, asc 升序)
            fields: 返回字段列表
            queries: 过滤条件列表（隐式 AND），使用 query_* 静态方法构造

        Returns:
            卡片列表响应
        """
        if fields is None:
            fields = ["title", "type", "status", "last_modify_time",
                      "last_modify_user", "create_time", "create_user",
                      "owner_users", "content", "seq_num"]

        body = {
            "fields": fields,
            "sorts": [{"field": sort_by, "order": sort_order}]
        }
        if queries:
            body["queries"] = queries

        return self._request(
            "POST",
            "/v1/project/project/card/searchByProject",
            params={"projectId": project_id,
                    "pageNumber": page, "pageSize": page_size},
            json_data=body
        )

    def create_card(self, project_id: str, card_type: str, title: str,
                    content: str = "", status: str = "open",
                    parent_id: str = None, owner_users: List[str] = None,
                    start_date: str = None, end_date: str = None,
                    estimate_workload: int = None,
                    auto_fill_owner: bool = True,
                    custom_fields: Dict[str, Any] = None,
                    biz_owner_users: List[str] = None) -> Dict:
        """
        创建卡片

        Args:
            project_id: 项目 ID
            card_type: 卡片类型 (task, story, bug, feature, epic 等)
            title: 卡片标题
            content: 卡片内容/描述
            status: 状态 (open, processing, closed)
            parent_id: 父卡片 ID (用于创建子任务)
            owner_users: 负责人用户名列表
            start_date: 开始日期 (毫秒时间戳字符串)
            end_date: 结束日期 (毫秒时间戳字符串)
            estimate_workload: 预估工时 (小时)
            auto_fill_owner: 是否自动填充负责人（默认 True）
            custom_fields: 自定义字段字典，如 {"custom_4_keyword": ["username"]}
            biz_owner_users: 业务负责人用户名列表（快捷方式，等同于 custom_fields["custom_4_keyword"]）

        Returns:
            创建结果响应
        """
        card_data = {
            "type": card_type,
            "title": title,
            "content": content,
            "project_id": project_id,
            "status": status
        }

        # 自动填充负责人
        if auto_fill_owner and not owner_users:
            current_user = self.get_current_user()
            if current_user:
                owner_users = [current_user]

        if parent_id:
            card_data["parent_id"] = parent_id
        if owner_users:
            card_data["owner_users"] = owner_users
        if start_date:
            card_data["start_date"] = start_date
        if end_date:
            card_data["end_date"] = end_date
        if estimate_workload is not None:
            card_data["estimate_workload"] = estimate_workload

        # 处理业务负责人（快捷方式）
        if biz_owner_users:
            card_data["custom_4_keyword"] = biz_owner_users
        elif auto_fill_owner and "custom_4_keyword" not in (custom_fields or {}):
            # 自动填充业务负责人（如果没有指定且开启了自动填充）
            current_user = self.get_current_user()
            if current_user:
                card_data["custom_4_keyword"] = [current_user]

        # 处理其他自定义字段
        if custom_fields:
            for key, value in custom_fields.items():
                card_data[key] = value

        return self._request(
            "POST",
            "/v1/project/project/card",
            params={"projectId": project_id},
            json_data=card_data
        )

    def create_story(self, project_id: str, title: str, content: str = "",
                     **kwargs) -> Dict:
        """创建 Story 卡片"""
        return self.create_card(project_id, "story", title, content, **kwargs)

    def create_task(self, project_id: str, title: str, content: str = "",
                    parent_id: str = None, **kwargs) -> Dict:
        """创建 Task 卡片"""
        return self.create_card(project_id, "task", title, content,
                                parent_id=parent_id, **kwargs)

    def create_bug(self, project_id: str, title: str, content: str = "",
                   **kwargs) -> Dict:
        """创建 Bug 卡片"""
        return self.create_card(project_id, "bug", title, content, **kwargs)

    def create_feature(self, project_id: str, title: str, content: str = "",
                       **kwargs) -> Dict:
        """创建 Feature 卡片"""
        return self.create_card(project_id, "feature", title, content, **kwargs)

    def batch_create_cards(self, project_id: str,
                           cards: List[Dict]) -> List[Dict]:
        """
        批量创建卡片

        Args:
            project_id: 项目 ID
            cards: 卡片列表，每个卡片是一个字典，包含 type, title, content 等字段

        Returns:
            创建结果列表
        """
        results = []
        for card in cards:
            card_type = card.pop("type", "task")
            title = card.pop("title", "")
            content = card.pop("content", "")

            result = self.create_card(
                project_id=project_id,
                card_type=card_type,
                title=title,
                content=content,
                **card
            )
            results.append({
                "title": title,
                "result": result
            })

        return results

    @staticmethod
    def date_to_timestamp(date_str: str) -> str:
        """
        将日期字符串转换为毫秒时间戳字符串

        Args:
            date_str: 日期字符串，支持 "YYYY-MM-DD" 或 "YYYY-MM-DD HH:MM:SS"

        Returns:
            毫秒时间戳字符串
        """
        from datetime import datetime
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(date_str, fmt)
                return str(int(dt.timestamp() * 1000))
            except ValueError:
                continue
        raise ValueError(f"无法解析日期: {date_str}，支持格式: YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS")

    # ==================== Query Builder 静态方法 ====================

    @staticmethod
    def query_eq(field: str, value: str) -> Dict:
        """精确匹配 {"type":"eq","field":"type","value":"story"}"""
        return {"type": "eq", "field": field, "value": value}

    @staticmethod
    def query_not_eq(field: str, value: str) -> Dict:
        """不等于"""
        return {"type": "notEq", "field": field, "value": value}

    @staticmethod
    def query_in(field: str, values: List[str]) -> Dict:
        """多值匹配 {"type":"in","field":"create_user","values":["a","b"]}"""
        return {"type": "in", "field": field, "values": values}

    @staticmethod
    def query_not_in(field: str, values: List[str]) -> Dict:
        """多值排除"""
        return {"type": "notIn", "field": field, "values": values}

    @staticmethod
    def query_between(field: str, start: str, end: str) -> Dict:
        """范围匹配 {"type":"between","field":"create_time","start":"ts1","end":"ts2"}"""
        return {"type": "between", "field": field, "start": start, "end": end}

    @staticmethod
    def query_gt(field: str, value: str) -> Dict:
        """大于"""
        return {"type": "gt", "field": field, "value": value}

    @staticmethod
    def query_gte(field: str, value: str) -> Dict:
        """大于等于"""
        return {"type": "gte", "field": field, "value": value}

    @staticmethod
    def query_lt(field: str, value: str) -> Dict:
        """小于"""
        return {"type": "lt", "field": field, "value": value}

    @staticmethod
    def query_lte(field: str, value: str) -> Dict:
        """小于等于"""
        return {"type": "lte", "field": field, "value": value}

    @staticmethod
    def query_exist(field: str) -> Dict:
        """字段存在"""
        return {"type": "exist", "field": field}

    @staticmethod
    def query_not_exist(field: str) -> Dict:
        """字段不存在"""
        return {"type": "notExist", "field": field}

    @staticmethod
    def query_contains(field: str, values: str) -> Dict:
        """包含文本（空格分隔多个词）"""
        return {"type": "contains", "field": field, "values": values}

    @staticmethod
    def query_not_contains(field: str, values: str) -> Dict:
        """不包含文本"""
        return {"type": "notContains", "field": field, "values": values}

    @staticmethod
    def query_keyword(values: str, fields: List[str] = None) -> Dict:
        """关键词搜索（跨字段）"""
        q = {"type": "keyword", "values": values}
        if fields:
            q["fields"] = fields
        return q

    @staticmethod
    def get_search_query_examples() -> Dict:
        """获取搜索 Query 子类型示例（静态参考，无需网络请求）"""
        return {
            "eq": {"type": "eq", "field": "type", "value": "story"},
            "notEq": {"type": "notEq", "field": "type", "value": "bug"},
            "in": {"type": "in", "field": "create_user", "values": ["a", "b"]},
            "notIn": {"type": "notIn", "field": "create_user", "values": ["a"]},
            "between": {"type": "between", "field": "create_time", "start": "ts1", "end": "ts2"},
            "gt": {"type": "gt", "field": "f1", "value": "1"},
            "gte": {"type": "gte", "field": "f1", "value": "1"},
            "lt": {"type": "lt", "field": "f1", "value": "1"},
            "lte": {"type": "lte", "field": "f1", "value": "1"},
            "exist": {"type": "exist", "field": "f1"},
            "notExist": {"type": "notExist", "field": "f1"},
            "contains": {"type": "contains", "field": "f1", "values": "v1 v2"},
            "notContains": {"type": "notContains", "field": "f1", "values": "v1 v2"},
            "keyword": {"type": "keyword", "values": "a b", "fields": ["title", "content"]},
        }

    def update_card(self, card_id: str, fields: Dict[str, Any]) -> Dict:
        """
        更新卡片（通用方法）

        Args:
            card_id: 卡片 ID
            fields: 要更新的字段字典，如:
                {
                    "title": "新标题",
                    "content": "新描述",
                    "start_date": "1710288000000",  # 毫秒时间戳
                    "end_date": "1710806400000",
                    "owner_users": ["username"],
                    "status": "custom_5",
                    ...
                }

        Returns:
            更新结果响应
        """
        return self._request(
            "PUT",
            f"/v1/project/project/card/{card_id}",
            json_data=fields
        )

    # ---- 卡片正文草稿 ----
    # 网页编辑器点「编辑」时先读草稿，有草稿就用草稿盖住正文。
    # 所以用 API 改了正文之后，必须同步或清掉草稿，否则一点编辑旧草稿又回来了。
    # 接口来自网页前端（接口文档里没有）：/v1/project/project/card/{id}/cardContent/draft

    def get_card_content_draft(self, card_id: str) -> Dict:
        """读取卡片正文草稿。返回里的 cardContentDraft 是 JSON 字符串，内含 contentDraft。"""
        return self._request("GET", f"/v1/project/project/card/{card_id}/cardContent/draft")

    def save_card_content_draft(self, card_id: str, content: str) -> Dict:
        """把草稿写成指定内容（网页编辑器自动保存用的同一个接口）。"""
        return self._request(
            "POST",
            f"/v1/project/project/card/{card_id}/cardContent/draft",
            json_data={"contentDraft": content}
        )

    def delete_card_content_draft(self, card_id: str) -> Dict:
        """删除草稿（等同网页上的「恢复到最新已发布版本」）。"""
        return self._request("DELETE", f"/v1/project/project/card/{card_id}/cardContent/draft")

    def update_card_content(self, card_id: str, content: str, draft: str = "delete") -> Dict:
        """
        更新卡片正文，并处理草稿，避免网页编辑时旧草稿盖回来。

        Args:
            card_id: 卡片 ID
            content: 新正文
            draft: "delete" 删掉草稿（默认）；"sync" 把草稿写成同样的内容；"keep" 不动草稿

        Returns:
            {"content": 正文更新结果, "draft": 草稿处理结果或 None}
        """
        res = self.update_card(card_id, {"content": content})
        draft_res = None
        if res.get("code") in (0, 200, None):
            if draft == "delete":
                draft_res = self.delete_card_content_draft(card_id)
            elif draft == "sync":
                draft_res = self.save_card_content_draft(card_id, content)
        return {"content": res, "draft": draft_res}

    def update_card_status(self, card_id: str, status: str) -> Dict:
        """
        更新卡片流程状态

        Args:
            card_id: 卡片 ID
            status: 目标状态码，常用值:
                - "open": 新建
                - "custom_5": 待开发
                - "custom_8": 开发中
                - "custom_11": 待测试
                - "custom_13": 测试中
                - "custom_14": 测试完成
                - "custom_23": 已完成
                （完整状态列表通过 get_project_schema 获取）

        Returns:
            更新结果响应
            注意: 错误码 5010 表示需要同时设置其它必填字段
                  错误码 5011 表示需要发起审批流
                  错误码 5013 表示审批中
        """
        return self._request(
            "PUT",
            f"/v1/project/project/card/{card_id}/status",
            params={"status": status}
        )

    def submit_status_approval(self, card_id: str, status: str,
                                stage_id: int, group_name: str,
                                approver_usernames: List[str]) -> Dict:
        """
        发起卡片状态变更审批

        当 update_card_status 返回错误码 5011（需要发起审批流）时使用此方法。

        Args:
            card_id: 卡片 ID
            status: 目标状态码
            stage_id: 审批阶段 ID（从 get_status_approval_template 获取）
            group_name: 审批用户组名称（如 "研发管理组"）
            approver_usernames: 审批人用户名列表

        Returns:
            审批流程响应
        """
        return self._request(
            "POST",
            f"/v1/project/project/card/{card_id}/status/approval",
            params={"status": status},
            json_data={
                "bpmUserChoosesRequest": {
                    "userChooses": [
                        {
                            "approvalFlowStageId": stage_id,
                            "approversChoose": [
                                {
                                    "approver": group_name,
                                    "usernames": approver_usernames
                                }
                            ]
                        }
                    ]
                }
            }
        )

    def get_status_approval_template(self, card_id: str, target_status: str) -> Dict:
        """
        获取状态变更审批模版

        Args:
            card_id: 卡片 ID
            target_status: 目标状态码

        Returns:
            审批模版响应，包含审批流程定义和阶段信息
        """
        return self._request(
            "GET",
            f"/v1/project/project/card/{card_id}/status/approvalTemplate",
            params={"targetStatus": target_status}
        )

    def change_card_status(self, card_id: str, status: str,
                           approver_usernames: List[str] = None) -> Dict:
        """
        变更卡片状态（智能方法，自动处理审批流）

        先尝试直接更新状态，如果需要审批则自动获取审批模版并发起审批。

        Args:
            card_id: 卡片 ID
            status: 目标状态码
            approver_usernames: 审批人用户名列表（当需要审批时必填）

        Returns:
            操作结果响应
        """
        # 先尝试直接更新
        result = self.update_card_status(card_id, status)

        if result.get("code") == 0:
            return result

        # 需要审批 (5011)
        if result.get("code") == 5011:
            if not approver_usernames:
                return {
                    "code": 5011,
                    "message": "状态流转需要审批，请提供审批人用户名列表 (approver_usernames)"
                }

            # 获取审批模版
            template = self.get_status_approval_template(card_id, status)
            if template.get("code") != 0:
                return template

            data = template["data"]
            stages = data.get("stages", [])
            if not stages:
                return {"code": -1, "message": "未找到审批阶段"}

            stage = stages[0]
            stage_id = int(stage["id"])
            # 审批人来源: approvers 字段（用户组名）
            group_name = stage["approvers"][0] if stage.get("approvers") else ""

            return self.submit_status_approval(
                card_id, status, stage_id, group_name, approver_usernames
            )

        # 其他错误直接返回
        return result

    def update_card_field(self, card_id: str, field: str, value: Any) -> Dict:
        """
        更新卡片单个字段

        Args:
            card_id: 卡片 ID
            field: 字段名，常用字段:
                - "title": 标题
                - "content": 描述
                - "start_date": 开始日期（毫秒时间戳字符串）
                - "end_date": 结束日期（毫秒时间戳字符串）
                - "owner_users": 负责人列表
                - "custom_4_keyword": 业务负责人/审批人列表
                - "estimate_workload": 预估工时
            不支持修改: 卡片类型/编号/父卡片/是否删除

        Returns:
            更新结果响应
        """
        return self._request(
            "PUT",
            f"/v1/project/project/card/{card_id}/fields/{field}",
            json_data=value
        )

    def update_card_fields(self, card_id: str, fields: Dict[str, Any]) -> Dict:
        """
        更新卡片多个字段

        Args:
            card_id: 卡片 ID
            fields: 要更新的字段字典

        Returns:
            更新结果响应
        """
        return self._request(
            "PUT",
            f"/v1/project/project/card/{card_id}/fields",
            json_data=fields
        )

    def get_card_events(self, card_id: str) -> Dict:
        """
        获取卡片的事件历史记录（包含状态变更、创建、更新等）

        Args:
            card_id: 卡片 ID

        Returns:
            事件历史列表响应，包含：
            - id: 事件ID
            - cardId: 卡片ID
            - date: 事件时间戳（毫秒）
            - user: 操作用户名
            - eventType: 事件类型 (CREATE, UPDATE, ADD_ATTACHMENT 等)
            - eventMsg: 事件描述
            - fieldDetailMsgs: 字段变更详情（状态变更时包含 fromMsg, toMsg, fromValue, toValue）
        """
        return self._request(
            "GET",
            f"/v1/project/project/card/{card_id}/event"
        )

    def get_project_schema(self, project_id: str) -> Dict:
        """
        获取项目的 schema 配置（包含状态映射等）

        Args:
            project_id: 项目 ID

        Returns:
            项目 schema 响应，包含状态码到状态名称的映射
        """
        return self._request(
            "GET",
            f"/v1/project/project/project/{project_id}/schema"
        )

    def get_card_status_history(self, card_id: str, project_id: str = None) -> List[Dict]:
        """
        获取卡片的状态变更历史（便捷方法）

        Args:
            card_id: 卡片 ID
            project_id: 项目 ID（可选，如果提供则会解析状态名称）

        Returns:
            状态变更历史列表，每项包含：
            - date: 变更时间（ISO格式）
            - user: 操作用户
            - from_status: 原状态码
            - to_status: 新状态码
            - from_name: 原状态名称（如果提供了project_id）
            - to_name: 新状态名称（如果提供了project_id）
        """
        from datetime import datetime

        # 获取事件历史
        events_resp = self.get_card_events(card_id)
        if events_resp.get("code") != 0:
            return []

        # 获取状态映射（如果提供了project_id）
        status_map = {}
        if project_id:
            schema_resp = self.get_project_schema(project_id)
            if schema_resp.get("code") == 0:
                schema_data = schema_resp.get("data", {})
                statuses = schema_data.get("statuses", [])
                for s in statuses:
                    status_map[s.get("key")] = s.get("name")

        # 解析状态变更
        history = []
        events = events_resp.get("data", [])

        for event in events:
            event_type = event.get("eventType")
            timestamp = event.get("date", 0)
            user = event.get("user", "")

            # 转换时间戳
            try:
                dt = datetime.fromtimestamp(timestamp / 1000)
                date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                date_str = str(timestamp)

            if event_type == "CREATE":
                # 创建事件
                history.append({
                    "date": date_str,
                    "user": user,
                    "action": "创建卡片",
                    "from_status": None,
                    "to_status": "open",
                    "from_name": None,
                    "to_name": status_map.get("open", "新建")
                })
            elif event_type == "UPDATE":
                # 更新事件，检查是否有状态变更
                event_msg = event.get("eventMsg", {})
                field_details = event_msg.get("fieldDetailMsgs", []) if isinstance(event_msg, dict) else []
                for field in field_details:
                    if field.get("fieldKey") == "status":
                        from_val = field.get("fromValue")
                        to_val = field.get("toValue")
                        history.append({
                            "date": date_str,
                            "user": user,
                            "action": "状态变更",
                            "from_status": from_val,
                            "to_status": to_val,
                            "from_name": status_map.get(from_val, field.get("fromMsg", from_val)),
                            "to_name": status_map.get(to_val, field.get("toMsg", to_val))
                        })

        return history

    def get_card_approval(self, card_id: str) -> Dict:
        """
        获取卡片的审核记录（BPM审批流程）

        Args:
            card_id: 卡片 ID

        Returns:
            审核记录响应，包含：
            - flows: 审批流程概要列表
            - details: 审批流程详情列表，每项包含 approval（审批信息）和 approvalStages（审批阶段）
        """
        return self._request(
            "GET",
            f"/v1/project/project/card/{card_id}/approval"
        )

    def get_card_approval_summary(self, card_id: str) -> List[Dict]:
        """
        获取卡片审核记录的格式化摘要（便捷方法）

        Args:
            card_id: 卡片 ID

        Returns:
            审核流程摘要列表，每项包含：
            - flow_name: 审批流程名称
            - flow_status: 审批流程状态 (FINISHED/PROCESSING/REJECTED等)
            - applicant: 发起人
            - create_time: 发起时间
            - from_status_name: 原状态名称
            - to_status_name: 目标状态名称
            - stages: 各审批阶段列表
        """
        from datetime import datetime

        resp = self.get_card_approval(card_id)
        if resp.get("code") != 0:
            return []

        results = []
        for detail in resp.get("data", {}).get("details", []):
            approval = detail.get("approval", {})

            # 解析 content 中的状态名称
            content = {}
            try:
                import json as _json
                content = _json.loads(approval.get("content", "{}"))
            except:
                pass

            create_ts = int(approval.get("gmtCreate", 0))
            try:
                create_time = datetime.fromtimestamp(create_ts / 1000).strftime("%Y-%m-%d %H:%M:%S")
            except:
                create_time = str(create_ts)

            stages = []
            for stage in detail.get("approvalStages", []):
                stage_info = {
                    "name": stage.get("approvalFlowStageName", ""),
                    "status": stage.get("status", ""),
                    "records": []
                }
                for rec in stage.get("records", []):
                    rec_ts = int(rec.get("gmtCreate", 0))
                    try:
                        rec_time = datetime.fromtimestamp(rec_ts / 1000).strftime("%Y-%m-%d %H:%M:%S")
                    except:
                        rec_time = str(rec_ts)
                    stage_info["records"].append({
                        "user": rec.get("username", ""),
                        "result": rec.get("result", ""),
                        "reason": rec.get("reason", ""),
                        "type": rec.get("recordType", ""),
                        "time": rec_time
                    })
                # 待审核人
                approvers = stage.get("approvers", [])
                if approvers:
                    stage_info["pending_approvers"] = [a.get("name", "") for a in approvers]
                stages.append(stage_info)

            results.append({
                "flow_name": approval.get("approvalFlowName", ""),
                "flow_status": approval.get("status", ""),
                "applicant": approval.get("username", ""),
                "create_time": create_time,
                "from_status_name": content.get("fromStatusName", ""),
                "to_status_name": content.get("toStatusName", ""),
                "stages": stages
            })

        return results

    def get_card_by_key(self, project_key: str, seq_num: int) -> Dict:
        """
        根据项目Key和卡片序号获取卡片详情

        Args:
            project_key: 项目 Key (如 "MojiWeather")
            seq_num: 卡片序号

        Returns:
            卡片详情响应
        """
        return self._request(
            "GET",
            f"/v1/project/project/card/{project_key}-{seq_num}"
        )

    @staticmethod
    def _branch_int64(value: Union[int, str], name: str) -> int:
        if isinstance(value, str) and value.isdecimal():
            value = int(value)
        if type(value) is not int or not 0 < value < 2**63:
            raise ValueError(f"{name} 必须是正的 int64 整数")
        return value

    @staticmethod
    def _branch_card_path(project_key: str, seq_num: Union[int, str]) -> str:
        if not isinstance(project_key, str) or not project_key.strip():
            raise ValueError("project_key 不能为空")
        card_number = EZoneAPI._branch_int64(seq_num, "seq_num")
        return f"/v1/project/project/card/{quote(project_key, safe='')}-{card_number}"

    def bind_code_branch(self, project_key: str, seq_num: Union[int, str], *,
                         project_id: Union[int, str], repo_id: Union[int, str],
                         relate_key: str) -> Dict:
        """将 ezCode 中已存在的分支绑定到卡片，返回原始响应。"""
        if not isinstance(relate_key, str) or not relate_key.strip():
            raise ValueError("relate_key 必须是非空字符串")

        card_path = self._branch_card_path(project_key, seq_num)
        return self._request(
            "PUT",
            f"{card_path}/bindCodeBranch",
            json_data={
                "projectId": self._branch_int64(project_id, "project_id"),
                "repoId": self._branch_int64(repo_id, "repo_id"),
                "refType": "BRANCH",
                "relateKey": relate_key,
            },
        )

    def bind_external_code_branch(
        self, project_key: str, seq_num: Union[int, str], *,
        external_system_type: str, external_system_id: Union[int, str],
        repo_id: Union[int, str], branch_name: str,
    ) -> Dict:
        """绑定已接入 EZone 的 GitLab 仓库中的已有分支，返回原始响应。"""
        if external_system_type not in ("GITLAB_PRIVATE", "GITLAB_PUBLIC"):
            raise ValueError("external_system_type 必须是 GITLAB_PRIVATE 或 GITLAB_PUBLIC")
        if not isinstance(branch_name, str) or not branch_name.strip():
            raise ValueError("branch_name 必须是非空字符串")

        body = {
            "exterSystemType": external_system_type,
            "exterSystemResourceType": "BRANCH",
            "exterSystemResourceId": branch_name,
        }
        for field, value in (
            ("exterSystemId", external_system_id),
            ("exterSystemRepoId", repo_id),
        ):
            if not (type(value) is int or isinstance(value, str)) or not str(value).strip():
                raise ValueError(f"{field} 必须是非空 ID")
            body[field] = str(value)

        card_path = self._branch_card_path(project_key, seq_num)
        return self._request("PUT", f"{card_path}/bindExterCodeTargets", json_data=body)

    def get_related_code(
        self, project_key: str, seq_num: Union[int, str], *,
        msg_type: Optional[str] = None,
        with_external_reference_values: Optional[bool] = None,
    ) -> Dict:
        """读取卡片关联的代码信息，返回原始响应。"""
        params: Dict[str, str] = {}
        if msg_type is not None:
            params["msgType"] = msg_type
        if with_external_reference_values is not None:
            params["withExternalReferenceValues"] = str(with_external_reference_values).lower()

        card_path = self._branch_card_path(project_key, seq_num)
        return self._request("GET", f"{card_path}/relateCodeMsg", params=params or None)

    def list_code_branches(self, repo_id: Union[int, str], *, page_num: int = 1,
                           page_size: int = 20, query: Optional[str] = None) -> Dict:
        """分页查询 ezCode 仓库中可绑定的分支，返回原始响应。"""
        return self._request("POST", "/v1/project/project/card/listBranches", params={
            "repoId": self._branch_int64(repo_id, "repo_id"),
            "pageNum": page_num,
            "pageSize": page_size,
            # The deployed endpoint requires query even when there is no filter.
            "query": "" if query is None else query,
        })

    def list_project_code_repos(self, project_id: Union[int, str]) -> Dict:
        """读取 EZone 项目已关联的代码仓库，返回原始响应。"""
        project_id = self._branch_int64(project_id, "project_id")
        return self._request("GET", f"/v1/project/project/project/{project_id}/repo")

    def delete_cards(self, card_ids: List[int]) -> Dict:
        """
        批量删除卡片（逻辑删除）

        Args:
            card_ids: 卡片 ID 列表（int64 格式）

        Returns:
            删除结果响应
            {
                "code": 0,  # 0 表示成功
                "data": null
            }

        Example:
            >>> api.delete_cards([1157325358376181760, 1157325358376181761])
        """
        # 确保 card_ids 是整数列表
        int_ids = [int(cid) for cid in card_ids]

        return self._request(
            "POST",
            "/v1/project/project/card/batch/delete",
            json_data=int_ids
        )

    def search_cards_by_parent(self, project_id: str, parent_id: str,
                               page: int = 1, page_size: int = 50) -> Dict:
        """
        搜索指定父卡片下的子卡片

        Args:
            project_id: 项目 ID
            parent_id: 父卡片 ID
            page: 页码
            page_size: 每页数量

        Returns:
            卡片列表响应
        """
        return self._request(
            "POST",
            "/v1/project/project/card/searchByProject",
            params={"projectId": project_id,
                    "pageNumber": page, "pageSize": page_size},
            json_data={
                "fields": ["title", "type", "status", "seq_num", "parent_id"],
                "filters": [
                    {"field": "parent_id", "operator": "=", "value": parent_id}
                ],
                "sorts": [{"field": "create_time", "order": "desc"}]
            }
        )

    def search_cards_cross_project(self, page: int = 1,
                                    page_size: int = 20,
                                    sort_by: str = "create_time",
                                    sort_order: str = "desc",
                                    fields: List[str] = None,
                                    queries: List[Dict] = None) -> Dict:
        """
        跨项目搜索卡片（搜索用户有权限的所有项目）

        Args:
            page: 页码
            page_size: 每页数量
            sort_by: 排序字段
            sort_order: 排序方向
            fields: 返回字段列表
            queries: 过滤条件列表（隐式 AND）

        Returns:
            卡片列表响应（与 search_cards 格式一致）

        注意:
            分页参数放在 query params 中才生效。
        """
        if fields is None:
            fields = ["title", "type", "status", "last_modify_time",
                      "last_modify_user", "create_time", "create_user",
                      "owner_users", "content", "seq_num", "project_id",
                      "start_date", "end_date"]

        body = {
            "fields": fields,
            "sorts": [{"field": sort_by, "order": sort_order}]
        }
        if queries:
            body["queries"] = queries

        return self._request(
            "POST",
            "/v1/project/project/card/searchByMemberProject",
            params={"pageNumber": page, "pageSize": page_size},
            json_data=body
        )

    def search_all_cards(self, project_id: str = None,
                         sort_by: str = "create_time",
                         sort_order: str = "desc",
                         fields: List[str] = None,
                         queries: List[Dict] = None,
                         cross_project: bool = False,
                         page_size: int = 100,
                         max_pages: int = 50,
                         filter_deleted: bool = True) -> List[Dict]:
        """
        自动翻页获取全部卡片

        Args:
            project_id: 项目 ID（cross_project=False 时必填）
            sort_by: 排序字段
            sort_order: 排序方向
            fields: 返回字段列表
            queries: 过滤条件列表
            cross_project: True 使用跨项目搜索，False 使用单项目搜索
            page_size: 每页数量（默认100，减少请求次数）
            max_pages: 最大翻页数（安全上限，默认50，最多5000条）
            filter_deleted: 是否过滤已删除的幽灵记录（默认True）

        Returns:
            所有卡片列表 [{"id": "...", "card": {...}}, ...]
        """
        all_items = []
        for page in range(1, max_pages + 1):
            if cross_project:
                result = self.search_cards_cross_project(
                    page=page, page_size=page_size,
                    sort_by=sort_by, sort_order=sort_order,
                    fields=fields, queries=queries
                )
            else:
                if not project_id:
                    raise ValueError("单项目搜索需要提供 project_id")
                result = self.search_cards(
                    project_id=project_id, page=page, page_size=page_size,
                    sort_by=sort_by, sort_order=sort_order,
                    fields=fields, queries=queries
                )

            if result.get("code") != 0:
                break

            items = result.get("data", {}).get("list", [])
            if not items:
                break

            if filter_deleted:
                items = [item for item in items
                         if item.get("card", {}).get("seq_num") is not None]

            all_items.extend(items)

            total = int(result.get("data", {}).get("total", 0))
            if page * page_size >= total:
                break

        return all_items

    def search_cards_by_creators_and_time(
        self,
        creators: List[str],
        date_from: str,
        date_to: str,
        card_type: str = "story",
        cross_project: bool = True,
        time_field: str = "create_time",
        fields: List[str] = None
    ) -> List[Dict]:
        """
        按创建者和时间范围搜索卡片（一站式便捷方法）

        Args:
            creators: 创建者用户名列表
            date_from: 起始日期 "YYYY-MM-DD"
            date_to: 结束日期 "YYYY-MM-DD"（包含当天，自动设为 23:59:59）
            card_type: 卡片类型（默认 "story"）
            cross_project: 是否跨项目搜索（默认 True）
            time_field: 时间过滤字段（默认 "create_time"，可选 "start_date"、"end_date"）
            fields: 返回字段列表

        Returns:
            匹配的卡片列表

        Example:
            cards = api.search_cards_by_creators_and_time(
                creators=["yi.chen", "yanshuang.liu"],
                date_from="2026-01-31",
                date_to="2026-02-28",
                card_type="story",
                cross_project=True
            )
        """
        start_ts = self.date_to_timestamp(date_from)
        end_ts = self.date_to_timestamp(f"{date_to} 23:59:59")

        queries = [
            self.query_eq("type", card_type),
            self.query_in("create_user", creators),
            self.query_between(time_field, start_ts, end_ts),
        ]

        return self.search_all_cards(
            queries=queries,
            cross_project=cross_project,
            fields=fields
        )

    def upload_attachment(
        self,
        card_id: str,
        file_path: str,
        description: str = ""
    ) -> Dict:
        """
        上传附件到卡片

        Args:
            card_id: 卡片ID
            file_path: 本地文件路径
            description: 附件描述/备注

        Returns:
            {
                "code": 0,
                "data": {
                    "id": 附件ID,
                    "fileName": "文件名",
                    "contentType": "文件类型",
                    "uploadTime": "上传时间",
                    "uploadUser": "上传人",
                    ...
                }
            }

        Example:
            >>> api.upload_attachment(
            ...     card_id="1157325358376181760",
            ...     file_path="/path/to/file.docx",
            ...     description="PRD需求文档"
            ... )
        """
        from pathlib import Path

        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        url = f"{self.BASE_URL}/v1/project/project/card/{card_id}/attachment"

        # 准备文件上传
        with open(file_path, 'rb') as f:
            files = {
                'file': (file_path.name, f, self._get_content_type(file_path.name))
            }

            params = {}
            if description:
                params['description'] = description

            # 文件上传时不能设置 Content-Type，让 requests 自动设置为 multipart/form-data
            upload_headers = {
                'access_token': self.headers['access_token'],
                'x-company-name': self.headers['x-company-name']
            }

            response = requests.post(
                url,
                headers=upload_headers,
                files=files,
                params=params,
                timeout=60  # 上传文件可能需要更长时间
            )

        return response.json()

    def _get_content_type(self, filename: str) -> str:
        """根据文件名推测 Content-Type"""
        import mimetypes
        content_type, _ = mimetypes.guess_type(filename)

        if content_type:
            return content_type

        # 常见文件类型映射
        ext_map = {
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.doc': 'application/msword',
            '.pdf': 'application/pdf',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.xls': 'application/vnd.ms-excel',
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.zip': 'application/zip',
            '.txt': 'text/plain',
            '.md': 'text/markdown',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
        }

        ext = Path(filename).suffix.lower()
        return ext_map.get(ext, 'application/octet-stream')


def get_token() -> str:
    """
    获取 EZone Token，按优先级：
    1. 环境变量 EZONE_TOKEN
    2. 配置文件 ~/.ezone_token
    3. 项目配置文件 .ezone_token

    Returns:
        Token 字符串

    Raises:
        ValueError: 未找到 Token
    """
    # 1. 环境变量
    token = os.environ.get("EZONE_TOKEN")
    if token:
        return token.strip()

    # 2. 用户主目录配置文件
    home_config = Path.home() / ".ezone_token"
    if home_config.exists():
        token = home_config.read_text().strip()
        if token:
            return token

    # 3. 当前项目配置文件
    local_config = Path(".ezone_token")
    if local_config.exists():
        token = local_config.read_text().strip()
        if token:
            return token

    raise ValueError(
        "未找到 EZone Token！请通过以下方式之一配置：\n"
        "1. 设置环境变量: export EZONE_TOKEN=your_token\n"
        "2. 创建配置文件: echo 'your_token' > ~/.ezone_token\n"
        "3. 项目配置文件: echo 'your_token' > .ezone_token\n"
        "\n获取 Token: EZone 个人设置 > 访问令牌"
    )


def main():
    """示例用法"""
    # 从环境变量或配置文件获取 token
    try:
        TOKEN = get_token()
        print(f"Token 已加载 (来源: 环境变量/配置文件)")
    except ValueError as e:
        print(f"错误: {e}")
        return

    api = EZoneAPI(token=TOKEN)

    # 1. 获取项目列表
    print("=== 项目列表 ===")
    projects = api.list_projects()
    if projects.get("code") == 0:
        # 注意: data 直接是列表，不是 {"list": [...]}
        project_list = projects["data"]
        if isinstance(project_list, dict):
            project_list = project_list.get("list", [])
        for p in project_list[:5]:
            print(f"  - {p['key']}: {p['name']} (ID: {p['id']})")

    # 2. 获取 MojiWeather 项目
    print("\n=== MojiWeather 项目 ===")
    moji = api.get_project_by_key("MojiWeather")
    if moji:
        print(f"  ID: {moji['id']}")
        print(f"  名称: {moji['name']}")

        # 3. 搜索现有卡片
        print("\n=== 最新卡片 ===")
        cards = api.search_cards(moji["id"], page_size=3)
        if cards.get("code") == 0:
            for item in cards["data"]["list"]:
                card = item["card"]
                print(f"  - [{card['type']}] {card['title'][:40]}...")


if __name__ == "__main__":
    main()
