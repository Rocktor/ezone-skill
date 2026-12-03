import unittest
from unittest.mock import patch, call

from ezone_api import EZoneAPI


class ContentDraftTests(unittest.TestCase):
    draft_path = "/v1/project/project/card/123/cardContent/draft"

    def setUp(self):
        self.api = EZoneAPI(token="test-token")
        request_patch = patch("ezone_api.requests.request")
        self.addCleanup(request_patch.stop)
        self.request = request_patch.start()
        self.request.return_value.status_code = 200
        self.request.return_value.json.return_value = {"code": 0, "data": {}}

    def expected(self, method, path, body=None):
        return call(method=method, url=f"{self.api.BASE_URL}{path}",
                    headers=self.api.headers, params=None, json=body, timeout=30)

    def test_read_save_delete_draft(self):
        self.api.get_card_content_draft("123")
        self.api.save_card_content_draft("123", "text")
        self.api.delete_card_content_draft("123")
        self.assertEqual(self.request.call_args_list, [
            self.expected("GET", self.draft_path),
            self.expected("POST", self.draft_path, {"contentDraft": "text"}),
            self.expected("DELETE", self.draft_path),
        ])

    def test_update_content_deletes_draft_by_default(self):
        self.api.update_card_content("123", "new")
        self.assertEqual(self.request.call_args_list, [
            self.expected("PUT", "/v1/project/project/card/123", {"content": "new"}),
            self.expected("DELETE", self.draft_path),
        ])

    def test_update_content_can_sync_or_keep_draft(self):
        self.api.update_card_content("123", "new", draft="sync")
        self.assertEqual(self.request.call_args_list[1],
                         self.expected("POST", self.draft_path, {"contentDraft": "new"}))
        self.request.reset_mock()
        self.api.update_card_content("123", "new", draft="keep")
        self.assertEqual(self.request.call_count, 1)

    def test_draft_untouched_when_content_update_fails(self):
        self.request.return_value.status_code = 403
        self.request.return_value.text = "denied"
        result = self.api.update_card_content("123", "new")
        self.assertEqual(self.request.call_count, 1)
        self.assertIsNone(result["draft"])


if __name__ == "__main__":
    unittest.main()
