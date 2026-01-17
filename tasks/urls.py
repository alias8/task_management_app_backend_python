from django.urls import path
from .views import (
    health_check,
    OrganizationView,
    UserViewSet,
    TaskViewSet,
    CommentViewSet,
    PageViewViewSet,
)

# User routes
user_list = UserViewSet.as_view({'get': 'list', 'post': 'create'})
user_detail = UserViewSet.as_view({'get': 'retrieve', 'delete': 'destroy'})
user_login = UserViewSet.as_view({'post': 'login'})
user_me = UserViewSet.as_view({'get': 'me'})

# Task routes
task_list = TaskViewSet.as_view({'get': 'list', 'post': 'create'})
task_detail = TaskViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'})

# Comment routes
comment_list = CommentViewSet.as_view({'get': 'list', 'post': 'create'})
comment_detail = CommentViewSet.as_view({'delete': 'destroy'})

# PageView routes
pageview_create = PageViewViewSet.as_view({'post': 'create'})
pageview_analytics = PageViewViewSet.as_view({'get': 'analytics'})
pageview_by_page = PageViewViewSet.as_view({'get': 'by_page'})
pageview_my_views = PageViewViewSet.as_view({'get': 'my_views'})

urlpatterns = [
    # Health
    path('health/', health_check, name='health'),

    # Organization
    path('api/org/', OrganizationView.as_view(), name='org-create'),

    # Users
    path('api/users/', user_list, name='user-list'),
    path('api/users/login', user_login, name='user-login'),
    path('api/users/me', user_me, name='user-me'),
    path('api/users/<uuid:pk>', user_detail, name='user-detail'),

    # Tasks
    path('api/tasks/', task_list, name='task-list'),
    path('api/tasks/<uuid:pk>', task_detail, name='task-detail'),

    # Comments (nested under tasks)
    path('api/tasks/<uuid:task_id>/comments', comment_list, name='comment-list'),
    path('api/tasks/<uuid:task_id>/comments/<uuid:pk>', comment_detail, name='comment-detail'),

    # PageViews
    path('api/views/', pageview_create, name='pageview-create'),
    path('api/views/analytics', pageview_analytics, name='pageview-analytics'),
    path('api/views/by-page', pageview_by_page, name='pageview-by-page'),
    path('api/views/my-views', pageview_my_views, name='pageview-my-views'),
]
