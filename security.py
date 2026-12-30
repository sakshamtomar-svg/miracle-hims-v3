from functools import wraps
from flask import abort
from flask_login import current_user

def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated or not current_user.active:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapped
    return decorator

def tenant_query(model):
    # Always scope tenant-owned records using the authenticated user's org.
    return model.query.filter(model.org_id == current_user.org_id)
