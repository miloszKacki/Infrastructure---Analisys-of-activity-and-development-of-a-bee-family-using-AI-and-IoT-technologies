import json
import os
import tempfile

from werkzeug.security import check_password_hash, generate_password_hash


USERS_PATH = os.environ.get(
    "BEE_USERS_PATH",
    os.path.join(os.path.dirname(__file__), "users.json"),
)


def _read_users():
    if not os.path.isfile(USERS_PATH):
        return []

    with open(USERS_PATH, "r", encoding="utf-8") as users_file:
        data = json.load(users_file)
    return data.get("users", [])


def _write_users(users):
    directory = os.path.dirname(USERS_PATH)
    file_descriptor, temporary_path = tempfile.mkstemp(
        dir=directory,
        prefix=".users.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as users_file:
            file_descriptor = None
            json.dump({"users": users}, users_file, indent=2)
            users_file.flush()
            os.fsync(users_file.fileno())
        os.replace(temporary_path, USERS_PATH)
    except Exception:
        if file_descriptor is not None:
            os.close(file_descriptor)
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        raise


def bootstrap_admin():
    users = _read_users()
    if users:
        return

    username = os.environ.get("BEE_ADMIN_USERNAME")
    password = os.environ.get("BEE_ADMIN_PASSWORD")
    if not username or not password:
        return

    _write_users(
        [
            {
                "username": username,
                "password_hash": generate_password_hash(password),
                "is_admin": True,
            }
        ]
    )


def authenticate(username, password):
    for user in _read_users():
        if user["username"] == username and check_password_hash(
            user["password_hash"], password
        ):
            return user
    return None


def username_exists(username):
    return any(user["username"] == username for user in _read_users())


def create_user(username, password):
    users = _read_users()
    users.append(
        {
            "username": username,
            "password_hash": generate_password_hash(password),
            "is_admin": False,
        }
    )
    _write_users(users)
