#!/usr/bin/env python3
# Owner rules (brief items 7 and 8): every brief TZ writes for a new session or subagent carries these rules.
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
NEVER_CANCEL = ('Rule (owner): a new message never cancels earlier work; it is added to it. Keep every earlier instruction and finish all of it. '
                'After an interruption, resume the same work without asking.')
NO_PAID = ('Rule (owner): no paid tests. Never run tests or benchmarks that make model calls, use plan usage or paid APIs. '
           'Free local tests and ESTIMATED numbers only.')
RULES = (NEVER_CANCEL, NO_PAID)


def with_rule(text):
    """text with every rule appended once; idempotent, so briefs passed through twice stay the same."""
    missing = [r for r in RULES if r not in text]
    if not missing:
        return text
    return (text.rstrip() + '\n' if text.strip() else '') + '\n'.join(missing) + '\n'
