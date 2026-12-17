"""Local application-policy model for one authenticated principal and one diagnostic operation.

This module does not import SST, consult an oracle, or perform any real action.
All times are elapsed seconds on the same experiment clock.
"""
def decide(*, at, issued_grant, ttl, session_until, same_incident, role_ok=True,
           withdrawal_seen_at=None):
    if ttl <= 0 or session_until < issued_grant or at < issued_grant:
        raise ValueError('Invalid time or lifetime')
    session = at < session_until
    visible = withdrawal_seen_at is not None and withdrawal_seen_at <= at
    fixed = session and role_ok and at < issued_grant + ttl and not visible
    return {'session_model':session, 'role_expiry':fixed,
            'role_expiry_incident':fixed and same_incident}
