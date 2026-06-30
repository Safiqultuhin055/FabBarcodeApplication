"""User domain services (business logic layer)."""
from django.contrib.auth import authenticate

from core.exceptions import NotFoundError, ValidationError

from .models import Role, User
from .repositories import UserRepository


class UserService:
    def __init__(self, repo: UserRepository | None = None):
        self.repo = repo or UserRepository()

    def authenticate(self, username: str, password: str) -> User:
        user = authenticate(username=username, password=password)
        if user is None:
            raise ValidationError("Invalid username or password.", code="invalid_credentials")
        if not user.is_active:
            raise ValidationError("Account is disabled.", code="account_disabled")
        return user

    def create_user(self, *, username, password, email="", role=Role.VIEWER, **extra) -> User:
        if self.repo.by_username(username):
            raise ValidationError("Username already taken.", code="username_taken")
        if email and self.repo.by_email(email):
            raise ValidationError("Email already registered.", code="email_taken")
        user = User(username=username, email=email, role=role, **extra)
        user.set_password(password)
        user.save()
        return user

    def update_user(self, pk, **fields) -> User:
        user = self.repo.get_by_id(pk)
        if not user:
            raise NotFoundError("User not found.")
        password = fields.pop("password", None)
        for k, v in fields.items():
            setattr(user, k, v)
        if password:
            user.set_password(password)
        user.save()
        return user

    def delete_user(self, pk) -> None:
        user = self.repo.get_by_id(pk)
        if not user:
            raise NotFoundError("User not found.")
        user.delete()

    def change_password(self, user: User, current: str, new: str) -> None:
        if not user.check_password(current):
            raise ValidationError("Current password is incorrect.", code="bad_password")
        user.set_password(new)
        user.save(update_fields=["password"])
