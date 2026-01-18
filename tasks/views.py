from __future__ import annotations

from datetime import timedelta
from typing import Any
from uuid import UUID

from django.conf import settings
from django.utils import timezone
from django.db.models import Count
from rest_framework import status, viewsets

from .cache import (
    cache_get,
    cache_set,
    get_analytics_cache_key,
    get_analytics_by_page_cache_key,
    get_task_list_cache_key,
    get_user_list_cache_key,
    invalidate_analytics_cache,
    invalidate_task_cache,
    invalidate_user_cache,
)
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import AllowAny, IsAuthenticated, BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Organization, User, Task, Comment, PageView, UserRole, TaskStatus
from .serializers import (
    OrganizationSerializer,
    UserSerializer,
    CreateUserSerializer,
    LoginSerializer,
    TaskSerializer,
    CreateTaskSerializer,
    UpdateTaskSerializer,
    CommentSerializer,
    AddCommentSerializer,
    PageViewSerializer,
    RecordPageViewSerializer,
)
from .authentication import generate_token, get_token_expiry


def get_jwt_payload(request: Request) -> dict[str, Any]:
    """Get JWT payload from request, with type safety."""
    return getattr(request, 'jwt_payload', {})


# Health endpoint
@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request: Request) -> Response:
    return Response('OK', status=status.HTTP_200_OK)


# Organization Views
class OrganizationView(APIView):
    permission_classes: list[type[BasePermission]] = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = OrganizationSerializer(data=request.data)
        if serializer.is_valid():
            name = serializer.validated_data.get('name')
            if not name:
                return Response(
                    {'error': 'Organization name is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            organization = Organization.objects.create(name=name)
            return Response(
                OrganizationSerializer(organization).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# User Views
class UserViewSet(viewsets.ViewSet):
    def get_permissions(self) -> list[BasePermission]:
        if self.action in ['create', 'login']:
            return [AllowAny()]
        return [IsAuthenticated()]

    def list(self, request: Request) -> Response:
        """Get all users in the organization."""
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))

        # Check cache
        cache_key = get_user_list_cache_key(org_id)
        cached = cache_get(cache_key)
        if cached is not None:
            return Response(cached)

        users = User.objects.filter(org_id=org_id)
        serializer = UserSerializer(users, many=True)
        response_data = serializer.data

        cache_set(cache_key, response_data, settings.CACHE_TTL['user_list'])
        return Response(response_data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        """Get user by ID (must belong to same org)."""
        if pk is None:
            return Response({'error': 'User ID required'}, status=status.HTTP_400_BAD_REQUEST)
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        try:
            user = User.objects.get(user_id=pk, org_id=org_id)
            serializer = UserSerializer(user)
            return Response(serializer.data)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    def create(self, request: Request) -> Response:
        """Create a new user."""
        serializer = CreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        org_id = data['orgId']
        email = data['email']

        # Check if org exists
        try:
            org = Organization.objects.get(org_id=org_id)
        except Organization.DoesNotExist:
            return Response(
                {'error': 'Unable to create user'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if email already exists in org
        if User.objects.filter(org_id=org_id, email=email).exists():
            return Response(
                {'error': 'Unable to create user'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create user
        user = User(
            org=org,
            name=data['name'],
            email=email,
            role=UserRole.MEMBER,
        )
        user.set_password(data['password'])
        user.save()

        # Invalidate user list cache for this org
        invalidate_user_cache(org_id)

        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def login(self, request: Request) -> Response:
        """Login user and return JWT token."""
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        org_id = data['orgId']
        email = data['email']
        password = data['password']

        try:
            user = User.objects.get(org_id=org_id, email=email)
        except User.DoesNotExist:
            return Response(
                {'error': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.check_password(password):
            return Response(
                {'error': 'Invalid credentials'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        token = generate_token(user)
        expiry = get_token_expiry(token)

        return Response({
            'token': token,
            'expiry': expiry,
            'type': 'Bearer'
        })

    @action(detail=False, methods=['get'])
    def me(self, request: Request) -> Response:
        """Get current authenticated user."""
        user = request.user
        if not isinstance(user, User):
            return Response(
                {'error': 'Not authenticated'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        serializer = UserSerializer(user)
        return Response(serializer.data)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        """Delete a user."""
        if pk is None:
            return Response({'error': 'User ID required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(user_id=pk)
            org_id = user.org_id
            user.delete()

            # Invalidate user list cache for this org
            invalidate_user_cache(org_id)

            return Response(status=status.HTTP_204_NO_CONTENT)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )


# Task Views
class TaskViewSet(viewsets.ViewSet):
    permission_classes: list[type[BasePermission]] = [IsAuthenticated]

    def list(self, request: Request) -> Response:
        """Get all tasks for the organization (paginated)."""
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))

        # Simple pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('size', 20))

        # Check cache
        cache_key = get_task_list_cache_key(org_id, page, page_size)
        cached = cache_get(cache_key)
        if cached is not None:
            return Response(cached)

        tasks = Task.objects.filter(org_id=org_id).order_by('-created_at')
        start = (page - 1) * page_size
        end = start + page_size

        paginated_tasks = tasks[start:end]
        total = tasks.count()

        serializer = TaskSerializer(paginated_tasks, many=True)
        response_data = {
            'content': serializer.data,
            'totalElements': total,
            'totalPages': (total + page_size - 1) // page_size,
            'number': page - 1,
            'size': page_size,
        }

        cache_set(cache_key, response_data, settings.CACHE_TTL['task_list'])
        return Response(response_data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        """Get task by ID."""
        if pk is None:
            return Response({'error': 'Task ID required'}, status=status.HTTP_400_BAD_REQUEST)
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        try:
            task = Task.objects.get(task_id=pk, org_id=org_id)
            serializer = TaskSerializer(task)
            return Response(serializer.data)
        except Task.DoesNotExist:
            return Response(
                {'error': 'Task not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    def create(self, request: Request) -> Response:
        """Create a new task."""
        serializer = CreateTaskSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        user_id = UUID(payload.get('userId', ''))

        task = Task.objects.create(
            org_id=org_id,
            user_id_of_creator_id=user_id,
            title=data['title'],
            task_description=data.get('taskDescription', ''),
            status=TaskStatus.OPEN,
        )

        # Invalidate task list cache for this org
        invalidate_task_cache(org_id)

        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)

    def update(self, request: Request, pk: str | None = None) -> Response:
        """Update a task."""
        if pk is None:
            return Response({'error': 'Task ID required'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = UpdateTaskSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        is_admin: bool = payload.get('isAdmin', False)

        try:
            task = Task.objects.get(task_id=pk, org_id=org_id)
        except Task.DoesNotExist:
            return Response(
                {'error': 'Task not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        data = serializer.validated_data

        # Only admin can change status
        if 'status' in data and not is_admin:
            return Response(
                {'error': 'Only admins can change task status'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'title' in data:
            task.title = data['title']
        if 'taskDescription' in data:
            task.task_description = data['taskDescription']
        if 'status' in data:
            task.status = data['status']

        task.save()

        # Invalidate task list cache for this org
        invalidate_task_cache(org_id)

        return Response(TaskSerializer(task).data)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        """Delete a task (cascades to comments)."""
        if pk is None:
            return Response({'error': 'Task ID required'}, status=status.HTTP_400_BAD_REQUEST)
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        try:
            task = Task.objects.get(task_id=pk, org_id=org_id)
            # Comments will be deleted via CASCADE
            task.delete()

            # Invalidate task list cache for this org
            invalidate_task_cache(org_id)

            return Response(status=status.HTTP_204_NO_CONTENT)
        except Task.DoesNotExist:
            return Response(
                {'error': 'Task not found'},
                status=status.HTTP_404_NOT_FOUND
            )


# Comment Views
class CommentViewSet(viewsets.ViewSet):
    permission_classes: list[type[BasePermission]] = [IsAuthenticated]

    def create(self, request: Request, task_id: str | None = None) -> Response:
        """Add a comment to a task."""
        if task_id is None:
            return Response({'error': 'Task ID required'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = AddCommentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        user_id = UUID(payload.get('userId', ''))

        try:
            task = Task.objects.get(task_id=task_id, org_id=org_id)
        except Task.DoesNotExist:
            return Response(
                {'error': 'Task not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        comment = Comment.objects.create(
            parent_task=task,
            parent_org_id=org_id,
            user_id_of_creator_id=user_id,
            body=serializer.validated_data['body'],
            is_edited=False,
        )

        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    def list(self, request: Request, task_id: str | None = None) -> Response:
        """List comments for a task (paginated)."""
        if task_id is None:
            return Response({'error': 'Task ID required'}, status=status.HTTP_400_BAD_REQUEST)
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))

        try:
            task = Task.objects.get(task_id=task_id, org_id=org_id)
        except Task.DoesNotExist:
            return Response(
                {'error': 'Task not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        comments = Comment.objects.filter(
            parent_task=task,
            parent_org_id=org_id
        ).select_related('user_id_of_creator').order_by('created_at')

        # Pagination
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('size', 20))
        start = (page - 1) * page_size
        end = start + page_size

        paginated_comments = comments[start:end]
        total = comments.count()

        # Build response with creator name
        result: list[dict[str, Any]] = []
        for comment in paginated_comments:
            data = CommentSerializer(comment).data
            data['creatorName'] = comment.user_id_of_creator.name
            result.append(data)

        return Response({
            'content': result,
            'totalElements': total,
            'totalPages': (total + page_size - 1) // page_size,
            'number': page - 1,
            'size': page_size,
        })

    def destroy(self, request: Request, task_id: str | None = None, pk: str | None = None) -> Response:
        """Delete a comment (only creator can delete)."""
        if task_id is None or pk is None:
            return Response({'error': 'Task ID and Comment ID required'}, status=status.HTTP_400_BAD_REQUEST)
        payload = get_jwt_payload(request)
        org_id = UUID(payload.get('orgId', ''))
        user_id = payload.get('userId', '')

        try:
            comment = Comment.objects.get(
                comment_id=pk,
                parent_task_id=UUID(task_id),
                parent_org_id=org_id
            )
        except Comment.DoesNotExist:
            return Response(
                {'error': 'Comment not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Only creator can delete
        if str(comment.user_id_of_creator_id) != user_id:
            return Response(
                {'error': 'Only the creator can delete this comment'},
                status=status.HTTP_403_FORBIDDEN
            )

        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# PageView Views
class PageViewViewSet(viewsets.ViewSet):
    permission_classes: list[type[BasePermission]] = [AllowAny]

    def create(self, request: Request) -> Response:
        """Record a page view."""
        serializer = RecordPageViewSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # Get user ID if authenticated
        user_id: str | None = None
        payload = get_jwt_payload(request)
        if payload:
            user_id = payload.get('userId')

        page_view = PageView.objects.create(
            user_id=user_id,
            page_name=serializer.validated_data['pageName'],
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
        )

        # Invalidate analytics caches
        invalidate_analytics_cache()

        return Response(PageViewSerializer(page_view).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def analytics(self, request: Request) -> Response:
        """Get global analytics."""
        cache_key = get_analytics_cache_key()
        cached = cache_get(cache_key)
        if cached is not None:
            return Response(cached)

        now = timezone.now()
        last_24h = now - timedelta(hours=24)
        last_7d = now - timedelta(days=7)

        total_views = PageView.objects.count()
        unique_visitors = PageView.objects.values('ip_address').distinct().count()
        views_last_24h = PageView.objects.filter(viewed_at__gte=last_24h).count()
        views_last_7d = PageView.objects.filter(viewed_at__gte=last_7d).count()

        response_data = {
            'totalViews': total_views,
            'uniqueVisitors': unique_visitors,
            'viewsLast24Hours': views_last_24h,
            'viewsLast7Days': views_last_7d,
        }

        cache_set(cache_key, response_data, settings.CACHE_TTL['analytics'])
        return Response(response_data)

    @action(detail=False, methods=['get'], url_path='by-page')
    def by_page(self, request: Request) -> Response:
        """Get views grouped by page name."""
        cache_key = get_analytics_by_page_cache_key()
        cached = cache_get(cache_key)
        if cached is not None:
            return Response(cached)

        page_counts = PageView.objects.values('page_name').annotate(
            count=Count('view_id')
        ).order_by('-count')

        result = {item['page_name']: item['count'] for item in page_counts}

        cache_set(cache_key, result, settings.CACHE_TTL['analytics_by_page'])
        return Response(result)

    @action(detail=False, methods=['get'], url_path='my-views')
    def my_views(self, request: Request) -> Response:
        """Get views for current IP/user."""
        ip_address = self._get_client_ip(request)

        # Check if authenticated
        payload = get_jwt_payload(request)
        user_id_str = payload.get('userId') if payload else None
        if user_id_str:
            views = PageView.objects.filter(user_id=user_id_str).order_by('-viewed_at')
        else:
            views = PageView.objects.filter(ip_address=ip_address).order_by('-viewed_at')

        serializer = PageViewSerializer(views, many=True)
        return Response(serializer.data)

    def _get_client_ip(self, request: Request) -> str:
        """Get client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
            return str(ip)

        x_real_ip = request.META.get('HTTP_X_REAL_IP')
        if x_real_ip:
            return str(x_real_ip)

        return str(request.META.get('REMOTE_ADDR', '127.0.0.1'))
