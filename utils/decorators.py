from functools import wraps
from flask import session, redirect, url_for, flash, request


def login_required(view):
    """Ensure the user is authenticated as an admin before accessing a route."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access the admin dashboard.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped_view
