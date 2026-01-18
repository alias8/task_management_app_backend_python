from __future__ import annotations

import re
from typing import Any

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import Token

from .models import Organization, User, Task, Comment, PageView, TaskStatus


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Custom token serializer that adds orgId and isAdmin claims."""

    @classmethod
    def get_token(cls, user: User) -> Token:
        token = super().get_token(user)
        token['sub'] = user.email
        token['orgId'] = str(user.org_id)
        token['isAdmin'] = user.is_admin
        return token


class OrganizationSerializer(serializers.ModelSerializer[Organization]):
    orgId = serializers.UUIDField(source='org_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = Organization
        fields = ['orgId', 'name', 'createdAt']
        read_only_fields = ['orgId', 'createdAt']


class UserSerializer(serializers.ModelSerializer[User]):
    userId = serializers.UUIDField(source='user_id', read_only=True)
    orgId = serializers.UUIDField(source='org_id', read_only=True)

    class Meta:
        model = User
        fields = ['userId', 'orgId', 'name', 'email', 'role']
        read_only_fields = ['userId', 'orgId', 'name', 'email']


class CreateUserSerializer(serializers.Serializer[dict[str, Any]]):
    orgId = serializers.UUIDField()
    name = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)

    def validate_email(self, value: str) -> str:
        email_regex = r'^[A-Za-z0-9+_.-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
        if not re.match(email_regex, value):
            raise serializers.ValidationError('Invalid email format')
        return value


class LoginSerializer(serializers.Serializer[dict[str, Any]]):
    orgId = serializers.UUIDField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6, write_only=True)


class LoginTokenSerializer(serializers.Serializer[dict[str, Any]]):
    token = serializers.CharField()
    expiry = serializers.IntegerField()
    type = serializers.CharField(default='Bearer')


class TaskSerializer(serializers.ModelSerializer[Task]):
    taskId = serializers.UUIDField(source='task_id', read_only=True)
    orgId = serializers.UUIDField(source='org_id', read_only=True)
    userIdOfCreator = serializers.UUIDField(source='user_id_of_creator_id', read_only=True)
    taskDescription = serializers.CharField(source='task_description', required=False, allow_blank=True, allow_null=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)

    class Meta:
        model = Task
        fields = ['taskId', 'orgId', 'userIdOfCreator', 'title', 'taskDescription', 'status', 'createdAt', 'updatedAt']
        read_only_fields = ['taskId', 'orgId', 'userIdOfCreator', 'createdAt', 'updatedAt']


class CreateTaskSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255)
    taskDescription = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class UpdateTaskSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField(max_length=255, required=False)
    taskDescription = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    status = serializers.ChoiceField(choices=TaskStatus.choices, required=False)


class CommentSerializer(serializers.ModelSerializer[Comment]):
    commentId = serializers.UUIDField(source='comment_id', read_only=True)
    parentTaskId = serializers.UUIDField(source='parent_task_id', read_only=True)
    parentOrgId = serializers.UUIDField(source='parent_org_id', read_only=True)
    userIdOfCreator = serializers.UUIDField(source='user_id_of_creator_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    isEdited = serializers.BooleanField(source='is_edited', read_only=True)

    class Meta:
        model = Comment
        fields = ['commentId', 'parentTaskId', 'parentOrgId', 'userIdOfCreator', 'body', 'createdAt', 'updatedAt', 'isEdited']
        read_only_fields = ['commentId', 'parentTaskId', 'parentOrgId', 'userIdOfCreator', 'createdAt', 'updatedAt', 'isEdited']


class CommentResponseSerializer(CommentSerializer):
    creatorName = serializers.CharField(read_only=True)

    class Meta(CommentSerializer.Meta):
        fields = CommentSerializer.Meta.fields + ['creatorName']


class AddCommentSerializer(serializers.Serializer[dict[str, Any]]):
    body = serializers.CharField()


class PageViewSerializer(serializers.ModelSerializer[PageView]):
    viewId = serializers.IntegerField(source='view_id', read_only=True)
    userId = serializers.UUIDField(source='user_id', read_only=True, allow_null=True)
    pageName = serializers.CharField(source='page_name')
    ipAddress = serializers.CharField(source='ip_address', read_only=True)
    userAgent = serializers.CharField(source='user_agent', read_only=True)
    viewedAt = serializers.DateTimeField(source='viewed_at', read_only=True)

    class Meta:
        model = PageView
        fields = ['viewId', 'userId', 'pageName', 'ipAddress', 'userAgent', 'viewedAt']
        read_only_fields = ['viewId', 'userId', 'ipAddress', 'userAgent', 'viewedAt']


class RecordPageViewSerializer(serializers.Serializer[dict[str, Any]]):
    pageName = serializers.CharField()
