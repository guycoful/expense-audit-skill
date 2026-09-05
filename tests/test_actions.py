import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('actions', Path(__file__).resolve().parents[1]/'skills/cashflow-analysis/scripts/check_actions.py')
actions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(actions)


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        (self.base/'request.txt').write_text('Synthetic fee review request for transaction b5',encoding='utf-8')
        self.item = dict(id='fee',finding='Documented fee',source_ids=['b5'],next_step='Send exact fee review request',status='ready',execution_mode='service',artifact='request.txt',waiting_for='authorization',request='Approve sending the prepared request to the named provider')

    def test_recommendations_without_preparation_fail(self):
        self.assertTrue(actions.check(dict(actions=[]),self.base))
        self.item['status']='proposed'
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))

    def test_actual_prepared_request_can_await_permission(self):
        self.assertEqual(actions.check(dict(actions=[self.item]),self.base),[])
        self.item['artifact']='missing.txt'
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))

    def test_approved_supported_action_cannot_be_left_idle(self):
        self.item.update(status='approved',authorization='Synthetic user approval, exact target and content',capability_available=True)
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))

    def test_submission_is_not_a_verified_saving(self):
        self.item.update(status='submitted',authorization='Synthetic scoped approval',execution_evidence='request.txt',history=[dict(event='Submitted to synthetic test sink',evidence='request.txt')])
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))
        self.item['verification_next']='Provider reply followed by actual fee credit'
        self.assertEqual(actions.check(dict(actions=[self.item]),self.base),[])
        self.item['status']='verified'
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))

    def test_local_artifact_completed_without_service_permission(self):
        self.item.update(status='verified',execution_mode='local',execution_evidence='request.txt',history=[dict(event='Prepared draft',evidence='request.txt')],verified_claim='Draft exists; nothing sent')
        self.assertEqual(actions.check(dict(actions=[self.item]),self.base),[])

    def test_financial_action_requires_user_completion_evidence(self):
        self.item.update(status='verified',execution_mode='human_final',execution_evidence='request.txt',history=[dict(event='Reported complete',evidence='request.txt')],verified_claim='Transfer completed')
        self.assertTrue(actions.check(dict(actions=[self.item]),self.base))

    def test_no_action_and_blocker_require_explanations(self):
        self.assertEqual(actions.check(dict(actions=[],no_action_reason='User explicitly requested analysis only'),self.base),[])
        self.item.update(status='blocked',blocker='No provider browser available',handoff='Prepared request.txt; user can paste it into provider secure messages')
        self.assertEqual(actions.check(dict(actions=[self.item]),self.base),[])
