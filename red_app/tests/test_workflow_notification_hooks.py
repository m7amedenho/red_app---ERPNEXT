from pathlib import Path
import unittest


ROOT = Path(__file__).parents[1]


class TestWorkflowNotificationHooks(unittest.TestCase):
	def test_workflow_action_hooks_cover_creation_and_completion(self):
		hooks = (ROOT / "hooks.py").read_text(encoding="utf-8")
		self.assertIn('"Workflow Action"', hooks)
		self.assertIn("on_workflow_action_created", hooks)
		self.assertIn("on_workflow_action_updated", hooks)

	def test_notification_uses_frappe_workflow_recipient_resolution(self):
		code = (ROOT / "mobile_notifications.py").read_text(encoding="utf-8")
		self.assertIn("get_users_next_action_data", code)
		self.assertIn("مطلوب إجراء على", code)
		self.assertIn("get_url_to_form", code)


if __name__ == "__main__":
	unittest.main()
