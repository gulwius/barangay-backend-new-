from django.urls import path
from . import api_views
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # public (no auth)
    path('public/tasks/', api_views.PublicTaskListView.as_view(), name='api_public_tasks'),
    path('public/tasks/<int:task_id>/', api_views.PublicTaskDetailView.as_view(), name='api_public_task_detail'),

    # admin/staff (auth required)
    path('tasks/', api_views.AdminTaskListCreateView.as_view(), name='api_tasks'),
    path('tasks/<int:task_id>/', api_views.PublicTaskDetailView.as_view(), name='api_task_detail'),
    path('equipment/', api_views.EquipmentListView.as_view(), name='api_equipment'),
    path('borrowing/', api_views.BorrowingListView.as_view(), name='api_borrowing'),

    # auth
    path('login/', api_views.LoginView.as_view(), name='api_login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # personnel
    path('my-tasks/', api_views.MyTasksView.as_view(), name='api_my_tasks'),
    path('my-submissions/', api_views.MySubmissionsView.as_view(), name='api_my_submissions'),
    path('tasks/<int:task_id>/submit/', api_views.SubmitProofView.as_view(), name='api_submit'),
    path('tasks/<int:task_id>/report/', api_views.ReportTaskView.as_view(), name='api_report'),

    # admin
    path('tasks/<int:task_id>/approve/', api_views.AdminTaskApproveView.as_view(), name='api_task_approve'),
    path('tasks/<int:task_id>/reject/', api_views.AdminTaskRejectView.as_view(), name='api_task_reject'),
    path('tasks/<int:task_id>/delete/', api_views.AdminTaskDeleteView.as_view(), name='api_task_delete'),
    path('users/', api_views.AdminUserListCreateView.as_view(), name='api_users'),
    path('users/<int:user_id>/update/', api_views.AdminUserUpdateView.as_view(), name='api_user_update'),
    path('reports/', api_views.AdminReportsListView.as_view(), name='api_reports'),
    path('change-password/', api_views.ChangePasswordView.as_view(), name='api_change_password'),
    path('profile/update/', api_views.ProfileUpdateView.as_view(), name='api_profile_update'),

    # push notifications
    path('push/vapid-key/', api_views.VAPIDPublicKeyView.as_view(), name='api_vapid_key'),
    path('push/subscribe/', api_views.PushSubscriptionView.as_view(), name='api_push_subscribe'),
]
