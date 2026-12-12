"""Six short templates that share one set of facts, so a date or a target is written once. Northmoor Bank is fictional."""
import re
from string import Template

FACTS = {
    'name': 'Liquidity reporting', 'sponsor': 'Finance director', 'problem': 'the liquidity report arrives at 08:20 after a manual fix',
    'outcome': 'ready without manual corrections', 'baseline': '08:20', 'target': '07:00', 'in_scope': 'core UK, core PL, treasury',
    'out_of_scope': 'customer data, campaign tool', 'cutover': '2027-06-14', 'gate': '5 clean days in a row, one of them a month end',
    'owner': 'Finance data', 'term': 'closed account', 'meaning': 'an account whose balance has reached zero after a closing request',
    'risk': 'the Polish team has no capacity before March', 'decision_by': '2027-01-29',
}
TEMPLATES = {
    'architecture vision': """Sponsor: $sponsor
Problem: $problem
Outcome: $name $outcome
Target: $target (today $baseline)
Main risk: $risk
Decision needed by: $decision_by""",
    'statement of architecture work': """Work: $name
In scope: $in_scope
Out of scope: $out_of_scope
Target: $target
Accepted when: $gate
Accepted by: $sponsor""",
    'data definition': """Term: $term
Meaning: $meaning
Owner: $owner""",
    'roadmap entry': """Work package: $name
Cutover: $cutover
Condition: $gate""",
    'architecture contract': """Between: architecture and the team $owner
Target: $target
Evidence: parallel run with $gate
Cutover: $cutover""",
    'exception': """Rule: $rule
Reason: $reason
Ends on: $ends_on
Closed by: $closed_by""",
}


def fields(template):
    return re.findall(r'\$(\w+)', template)


def render(name, facts):
    """(text, []) or (None, missing facts). A document with holes is not produced."""
    missing = [f for f in dict.fromkeys(fields(TEMPLATES[name])) if not facts.get(f)]
    return (None, missing) if missing else (Template(TEMPLATES[name]).substitute(facts), [])
