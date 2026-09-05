"""Check recorded action handoff consistency, not consent or provider execution."""
import argparse
import json
from pathlib import Path


def check(case, base):
    issues = []
    actions = case.get('actions')
    if not isinstance(actions, list):
        return ['actions must be a list']
    if not actions and not case.get('no_action_reason'):
        return ['No actions and no evidence-based no_action_reason']
    seen = set()
    for action in actions:
        if not isinstance(action, dict):
            issues.append('Action must be an object')
            continue
        aid = str(action.get('id', '?'))
        def fail(message):
            issues.append(f'{aid}: {message}')
        for key in ('id', 'finding', 'source_ids', 'next_step'):
            if not action.get(key):
                fail(f'Missing {key}')
        if aid in seen:
            fail('Duplicate action ID')
        seen.add(aid)
        status = action.get('status')
        mode = action.get('execution_mode')
        if mode not in ('local', 'service', 'human_final'):
            fail('Invalid execution_mode')
        if status not in ('proposed', 'ready', 'approved', 'submitted', 'verified', 'declined', 'blocked'):
            fail('Invalid status')
        if status == 'proposed':
            fail('Unresolved proposal: prepare it or document a concrete blocker')
        if status == 'approved':
            if not action.get('authorization'):
                fail('Missing authorization record')
            fail('Approved action left unfinished: execute supported work or record its blocker/human handoff')
        if status in ('ready', 'submitted', 'verified'):
            evidence_key = 'artifact' if status == 'ready' else 'execution_evidence'
            value = action.get(evidence_key)
            if not isinstance(value, str) or not value.strip() or not (base / value).is_file():
                fail(f'Missing local {evidence_key} file')
        if status == 'ready':
            if action.get('waiting_for') not in ('authorization', 'information', 'human_action') or not action.get('request'):
                fail('Ready action requires an exact outstanding request')
        if status == 'blocked' and (not action.get('blocker') or not action.get('handoff')):
            fail('Blocked action requires reason and useful handoff')
        if status == 'declined' and not action.get('decision_evidence'):
            fail('Declined action requires the user decision evidence')
        if status in ('submitted', 'verified'):
            history = action.get('history')
            if not isinstance(history, list) or not history or any(not isinstance(h, dict) or not h.get('event') or not h.get('evidence') for h in history):
                fail('Missing execution history with evidence')
            if mode == 'service' and not action.get('authorization'):
                fail('Missing specific service authorization record')
            if mode == 'human_final' and not action.get('user_completion_evidence'):
                fail('Human-final action requires evidence of user completion')
        if status == 'submitted' and not action.get('verification_next'):
            fail('Submitted request needs next verification criterion')
        if status == 'verified' and not action.get('verified_claim'):
            fail('Verified action needs an exact evidence-supported claim')
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding='utf-8-sig'))
        if not isinstance(case, dict):
            raise ValueError('Case must be an object')
        issues = check(case, args.case.resolve().parent)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f'Invalid action record: {exc}\n')
    print(json.dumps({'handoff_complete': not issues, 'issues': issues,
                      'scope': 'Recorded state only; not proof of consent, relevance or provider execution.'}, indent=2))
    raise SystemExit(1 if issues else 0)


if __name__ == '__main__':
    main()
