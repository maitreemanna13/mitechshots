"""Architecture rules that run on every change, so that people only meet about the rest. Northmoor Bank is fictional."""

APPROVED = {'object storage', 'delta tables', 'spark job', 'sql warehouse'}
REGIONS = {'uk-south', 'pl-central'}


def home_region(change):
    if change.get('personal') and not set(change['regions']) <= REGIONS:
        return f"personal data in {', '.join(sorted(set(change['regions']) - REGIONS))}"


def has_owner(change):
    return None if change.get('owner') else 'no owner'


def not_public(change):
    return 'storage is public' if change.get('public') else None


def deletion_works(change):
    if change.get('personal') and not change.get('erase_job'):
        return 'personal data without a way to erase it'


GUARDRAILS = [home_region, has_owner, not_public, deletion_works]     # a machine can decide these


def route(change):
    """(who decides, reasons). Blocked: repair it. Architecture: changes the shape. Advice: one conversation. Team: go."""
    broken = [m for rule in GUARDRAILS if (m := rule(change))]
    if broken:
        return 'blocked', broken
    if change.get('crosses_domains') or change.get('hard_to_reverse'):
        return 'architecture', ['affects other domains' if change.get('crosses_domains') else 'hard to reverse']
    new = sorted(set(change['uses']) - APPROVED)
    return ('advice', [f"new technology: {', '.join(new)}"]) if new else ('team', [])


CHANGES = {
    'add a column to the credit table': dict(uses=['delta tables'], regions=['uk-south'], owner='Risk data'),
    'copy customers to a US test area': dict(uses=['object storage'], regions=['us-east'], owner='Marketing', personal=True, erase_job=True),
    'try a vector index for policies': dict(uses=['object storage', 'vector index'], regions=['uk-south'], owner='Help desk'),
    'change the shared customer key': dict(uses=['delta tables'], regions=['uk-south', 'pl-central'], owner='Customer data', personal=True,
                                           erase_job=True, crosses_domains=True),
    'publish branch opening hours': dict(uses=['object storage'], regions=['uk-south'], public=True),
}
