
from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    role_name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.role_name


class Department(models.Model):
    department_name = models.CharField(max_length=100, unique=True)
    contact_email = models.EmailField(unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.department_name


class User(AbstractUser):
    work_email = models.EmailField(unique=True)

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )

    def __str__(self):
        return self.username
