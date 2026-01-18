from __future__ import annotations

import uuid
from typing import Any

from django.db import models
from django.contrib.auth.hashers import make_password, check_password


class Organization(models.Model):
    org_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'organizations'

    def __str__(self) -> str:
        return self.name


class UserRole(models.TextChoices):
    ADMIN = 'ADMIN', 'Admin'
    MEMBER = 'MEMBER', 'Member'


class User(models.Model):
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='users')
    name = models.CharField(max_length=255)
    email = models.EmailField(max_length=255)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.MEMBER)

    class Meta:
        db_table = 'users'
        indexes = [
            models.Index(fields=['org']),
            models.Index(fields=['email']),
        ]
        unique_together = [['org', 'email']]

    def __str__(self) -> str:
        return f"{self.name} ({self.email})"

    def set_password(self, raw_password: str) -> None:
        self.password = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password)

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN


class TaskStatus(models.TextChoices):
    OPEN = 'OPEN', 'Open'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    CLOSED = 'CLOSED', 'Closed'


class Task(models.Model):
    task_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='tasks')
    user_id_of_creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    title = models.CharField(max_length=255)
    task_description = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=TaskStatus.choices, default=TaskStatus.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tasks'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['org']),
            models.Index(fields=['user_id_of_creator']),
            models.Index(fields=['status']),
        ]

    def __str__(self) -> str:
        return self.title


class Comment(models.Model):
    comment_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    parent_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    parent_org = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='comments')
    user_id_of_creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_edited = models.BooleanField(default=False)

    class Meta:
        db_table = 'comments'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['parent_task']),
            models.Index(fields=['parent_org']),
            models.Index(fields=['user_id_of_creator']),
        ]

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk:
            try:
                Comment.objects.get(pk=self.pk)
                self.is_edited = True
            except Comment.DoesNotExist:
                pass
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Comment by {self.user_id_of_creator.name} on {self.parent_task.title}"


class PageView(models.Model):
    view_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='page_views')
    page_name = models.CharField(max_length=255)
    ip_address = models.CharField(max_length=45)
    user_agent = models.TextField(blank=True, null=True)
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'page_views'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['page_name']),
            models.Index(fields=['ip_address']),
            models.Index(fields=['viewed_at']),
        ]

    def __str__(self) -> str:
        return f"View of {self.page_name} from {self.ip_address}"
