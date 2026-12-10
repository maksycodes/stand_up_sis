"""Synthetic policy feasibility prototype. No LLM, CI or merge API integration."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Assessment:
    score: float | None
    sensitive: bool = False
    critical: bool = False
    verdict: str | None = 'approve'
    ci_passed: bool | None = True

@dataclass(frozen=True)
class Decision:
    recommendation: str
    reason: str
    effective_policy: str = 'EXISTING_POLICY_UNCHANGED'

def route(a: Assessment) -> Decision:
    if a.ci_passed is False:
        return Decision('BLOCK_UNDER_EXISTING_CI','Mandatory checks failed')
    if a.sensitive or a.critical or a.verdict == 'do not ship':
        return Decision('MANDATORY_ESCALATION','Sensitive change or critical finding/verdict')
    if a.ci_passed is not True or a.verdict not in ('approve','needs clarification'):
        return Decision('EXISTING_POLICY_FALLBACK','Missing or invalid assessment data')
    if a.verdict == 'needs clarification':
        return Decision('MANDATORY_ESCALATION','Unresolved reviewer uncertainty')
    s = a.score
    if type(s) not in (int,float) or not isfinite(s) or not 0 <= s <= 100:
        return Decision('EXISTING_POLICY_FALLBACK','Invalid risk index')
    if s < 50:
        return Decision('REDUCED_REVIEW_CANDIDATE','Index below 50')
    if s <= 70:
        return Decision('ONE_REVIEWER','Index between 50 and 70 inclusive')
    return Decision('TWO_REVIEWERS','Index above 70')

if __name__ == '__main__':
    cases = [('Documentation',Assessment(12)),('Feature',Assessment(58)),('Complex change',Assessment(81)),('Authentication',Assessment(12,sensitive=True)),('Critical finding',Assessment(5,critical=True)),('Failed CI',Assessment(8,ci_passed=False)),('Missing AI',Assessment(8,verdict=None))]
    for name,a in cases:
        d=route(a)
        print(f'{name:20} | {d.recommendation:28} | {d.effective_policy}')
