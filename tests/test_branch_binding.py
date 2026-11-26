import unittest
from unittest.mock import patch

from ezone_api import EZoneAPI


class BranchBindingTests(unittest.TestCase):
    card_path = "/v1/project/project/card/Demo-42"

    def setUp(self):
        self.api = EZoneAPI(token="test-token")
        request_patch = patch("ezone_api.requests.request")
        self.addCleanup(request_patch.stop)
        self.request = request_patch.start()
        self.request.return_value.status_code = 200
        self.response = {"code": 0, "data": {}}
        self.request.return_value.json.return_value = self.response

    def assert_request(self, method, path, *, params=None, body=None):
        self.request.assert_called_once_with(
            method=method,
            url=f"{self.api.BASE_URL}{path}",
            headers=self.api.headers,
            params=params,
            json=body,
            timeout=30,
        )

    def test_bind_ezcode_preserves_int64_and_full_branch(self):
        result = self.api.bind_code_branch(
            "Demo", "42", project_id="844795161124806656",
            repo_id="9007199254740993", relate_key="feature/demo-42",
        )
        self.assertIs(result, self.response)
        self.assert_request("PUT", self.card_path + "/bindCodeBranch", body={
            "projectId": 844795161124806656,
            "repoId": 9007199254740993,
            "refType": "BRANCH",
            "relateKey": "feature/demo-42",
        })

    def test_bind_external_uses_gitlab_endpoint_and_string_ids(self):
        result = self.api.bind_external_code_branch(
            "Demo", 42, external_system_type="GITLAB_PRIVATE",
            external_system_id=0, repo_id=321, branch_name="feature/demo-42",
        )
        self.assertIs(result, self.response)
        self.assert_request("PUT", self.card_path + "/bindExterCodeTargets", body={
            "exterSystemType": "GITLAB_PRIVATE",
            "exterSystemId": "0",
            "exterSystemRepoId": "321",
            "exterSystemResourceType": "BRANCH",
            "exterSystemResourceId": "feature/demo-42",
        })

    def test_get_related_code_omits_unspecified_parameters(self):
        self.assertIs(self.api.get_related_code("Demo", 42), self.response)
        self.assert_request("GET", self.card_path + "/relateCodeMsg")

    def test_get_related_code_serializes_explicit_boolean(self):
        for value in (True, False):
            with self.subTest(value=value):
                self.request.reset_mock()
                self.api.get_related_code(
                    "Demo", 42, msg_type="BRANCH", with_external_reference_values=value,
                )
                self.assert_request("GET", self.card_path + "/relateCodeMsg", params={
                    "msgType": "BRANCH", "withExternalReferenceValues": str(value).lower(),
                })

    def test_list_candidates_uses_query_parameters(self):
        self.assertIs(self.api.list_code_branches(
            "9007199254740993", page_num=2, page_size=10, query="feature/demo-42",
        ), self.response)
        self.assert_request("POST", "/v1/project/project/card/listBranches", params={
            "repoId": 9007199254740993, "pageNum": 2, "pageSize": 10,
            "query": "feature/demo-42",
        })

    def test_list_candidates_sends_empty_query_by_default(self):
        self.api.list_code_branches(123)
        self.assert_request("POST", "/v1/project/project/card/listBranches", params={
            "repoId": 123, "pageNum": 1, "pageSize": 20, "query": "",
        })

    def test_invalid_targets_send_no_request(self):
        with self.assertRaises(ValueError):
            self.api.bind_code_branch(
                "Demo", 42, project_id=1, repo_id=2**63, relate_key="feature/demo-42",
            )
        with self.assertRaises(ValueError):
            self.api.bind_external_code_branch(
                "Demo", 42, external_system_type="GITLAB_PUBLIC",
                external_system_id=0, repo_id=321, branch_name=" ",
            )
        self.request.assert_not_called()

    def test_list_project_code_repos_preserves_int64(self):
        self.assertIs(self.api.list_project_code_repos("844795161124806656"), self.response)
        self.assert_request("GET", "/v1/project/project/project/844795161124806656/repo")

    def test_binding_api_error_is_returned_without_retry(self):
        error = {"code": 403, "message": "permission denied"}
        self.request.return_value.json.return_value = error
        result = self.api.bind_code_branch(
            "Demo", 42, project_id=1, repo_id=2, relate_key="main",
        )
        self.assertIs(result, error)
        self.request.assert_called_once()
