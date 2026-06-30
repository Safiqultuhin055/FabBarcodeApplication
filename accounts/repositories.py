"""User data access."""
from core.repositories import BaseRepository

from .models import Role, User


class UserRepository(BaseRepository[User]):
    model = User

    def by_username(self, username: str):
        return self.model.objects.filter(username__iexact=username).first()

    def by_email(self, email: str):
        return self.model.objects.filter(email__iexact=email).first()

    def by_role(self, role: str):
        return self.model.objects.filter(role=role)

    def admins(self):
        return self.by_role(Role.ADMIN)

    def active_count(self) -> int:
        return self.model.objects.filter(is_active=True).count()
