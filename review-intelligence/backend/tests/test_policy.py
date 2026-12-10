import unittest
from policy import Assessment, route

class PolicyTests(unittest.TestCase):
    def test_low(self): self.assertEqual(route(Assessment(12)).recommendation,'REDUCED_REVIEW_CANDIDATE')
    def test_below_50(self): self.assertEqual(route(Assessment(49.99)).recommendation,'REDUCED_REVIEW_CANDIDATE')
    def test_50(self): self.assertEqual(route(Assessment(50)).recommendation,'ONE_REVIEWER')
    def test_70(self): self.assertEqual(route(Assessment(70)).recommendation,'ONE_REVIEWER')
    def test_above_70(self): self.assertEqual(route(Assessment(70.01)).recommendation,'TWO_REVIEWERS')
    def test_sensitive(self): self.assertEqual(route(Assessment(0,sensitive=True)).recommendation,'MANDATORY_ESCALATION')
    def test_critical(self): self.assertEqual(route(Assessment(0,critical=True)).recommendation,'MANDATORY_ESCALATION')
    def test_negative_verdict(self): self.assertEqual(route(Assessment(0,verdict='do not ship')).recommendation,'MANDATORY_ESCALATION')
    def test_uncertainty(self): self.assertEqual(route(Assessment(0,verdict='needs clarification')).recommendation,'MANDATORY_ESCALATION')
    def test_failed_ci(self): self.assertEqual(route(Assessment(0,ci_passed=False)).recommendation,'BLOCK_UNDER_EXISTING_CI')
    def test_missing_ci(self): self.assertEqual(route(Assessment(0,ci_passed=None)).recommendation,'EXISTING_POLICY_FALLBACK')
    def test_missing_ai(self): self.assertEqual(route(Assessment(0,verdict=None)).recommendation,'EXISTING_POLICY_FALLBACK')
    def test_invalid_score(self):
        for s in [None,-1,101,float('nan'),float('inf'),'50',True]:
            with self.subTest(score=s): self.assertEqual(route(Assessment(s)).recommendation,'EXISTING_POLICY_FALLBACK')
    def test_failed_ci_precedence(self): self.assertEqual(route(Assessment(0,sensitive=True,ci_passed=False)).recommendation,'BLOCK_UNDER_EXISTING_CI')
    def test_shadow(self):
        for a in [Assessment(0),Assessment(50),Assessment(71),Assessment(0,sensitive=True),Assessment(0,ci_passed=False),Assessment(None)]:
            self.assertEqual(route(a).effective_policy,'EXISTING_POLICY_UNCHANGED')

if __name__=='__main__': unittest.main()
