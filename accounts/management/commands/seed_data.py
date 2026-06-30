"""Seed the database with an admin user, sample users, an API key, and
some demo barcode history / API logs so the dashboard looks alive."""
import os
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Role, User
from apikeys.models import APIKey
from apilogs.models import ActivityLog, ApiLog
from barcodes.models import BarcodeHistory
from barcodes.types import SUPPORTED_TYPES


class Command(BaseCommand):
    help = "Seed initial users and demo data."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true",
                            help="Also create demo barcode history & logs.")

    def handle(self, *args, **options):
        admin_username = os.environ.get("ADMIN_USERNAME", "admin")
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@dbl-digital.com")
        admin_password = os.environ.get("ADMIN_PASSWORD", "Admin@12345")

        admin, created = User.objects.get_or_create(
            username=admin_username,
            defaults={"email": admin_email, "role": Role.ADMIN,
                      "is_staff": True, "is_superuser": True,
                      "full_name": "System Administrator"},
        )
        if created:
            admin.set_password(admin_password)
            admin.save()
            self.stdout.write(self.style.SUCCESS(f"Created admin '{admin_username}'."))
        else:
            self.stdout.write(f"Admin '{admin_username}' already exists.")

        # Sample developer & viewer
        for uname, role, name in [
            ("developer", Role.DEVELOPER, "Demo Developer"),
            ("viewer", Role.VIEWER, "Demo Viewer"),
        ]:
            u, c = User.objects.get_or_create(
                username=uname,
                defaults={"email": f"{uname}@dbl-digital.com", "role": role,
                          "full_name": name},
            )
            if c:
                u.set_password("Passw0rd!")
                u.save()
                self.stdout.write(self.style.SUCCESS(f"Created {role} '{uname}'."))

        # API key for admin
        if not APIKey.objects.filter(owner=admin).exists():
            key, raw = APIKey.generate(name="Default Admin Key", owner=admin)
            self.stdout.write(self.style.WARNING(f"Admin API key (save it!): {raw}"))

        if options["demo"]:
            self._seed_demo(admin)

        ActivityLog.record(admin, "seed", target="database", detail="Initial seed")
        self.stdout.write(self.style.SUCCESS("Seed complete."))

    def _seed_demo(self, admin):
        if BarcodeHistory.objects.exists():
            self.stdout.write("Demo data already present — skipping.")
            return
        now = timezone.now()
        types = [t.key for t in SUPPORTED_TYPES]
        for i in range(120):
            t = random.choice(types)
            when = now - timedelta(days=random.randint(0, 29), minutes=random.randint(0, 1440))
            value = f"DEMO{random.randint(10000, 99999)}"
            ok = random.random() > 0.08

            bh = BarcodeHistory.objects.create(
                value=value, barcode_type=t,
                image_url=f"https://barcode.tec-it.com/barcode.ashx?data={value}&code={t}",
                user=admin, success=True, response_time_ms=random.randint(40, 400),
            )
            al = ApiLog.objects.create(
                method="GET", path="/api/barcode", status_code=200 if ok else 502,
                response_time_ms=random.randint(40, 500), client_ip="127.0.0.1",
                user=admin, barcode_type=t, barcode_value=value, success=ok,
            )
            # auto_now_add ignores supplied created_at; override via update().
            BarcodeHistory.objects.filter(pk=bh.pk).update(created_at=when)
            ApiLog.objects.filter(pk=al.pk).update(created_at=when)
        self.stdout.write(self.style.SUCCESS("Created 120 demo barcodes + API logs."))
