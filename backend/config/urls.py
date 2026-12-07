from django.contrib import admin
from django.urls import path

from apps.common import api_views as common_api_views
from apps.companies import api_views as companies_api_views
from apps.drives import api_views as drives_api_views
from apps.experiences import api_views as experiences_api_views
from apps.moderation import api_views as moderation_api_views
from apps.resources import api_views as resources_api_views
from apps.reviews import api_views as reviews_api_views
from apps.universities import api_views as universities_api_views
from apps.users import admin_auth_views, api_views as users_api_views, views
from apps.workspace import api_views as workspace_api_views

urlpatterns = [
    path("api/v1/health/", common_api_views.health_check),
    path("api/v1/auth/google/", views.google_login),
    path("api/v1/auth/login/", views.email_login),
    path("api/v1/auth/register/", views.email_register),
    path("api/v1/auth/me/", views.current_user),
    path("api/v1/auth/profile/", views.profile_detail),
    path("api/v1/auth/onboarding/", users_api_views.complete_onboarding),
    path("api/v1/auth/logout/", views.sign_out),
    path("api/v1/programmes/", universities_api_views.list_programmes),
    path("api/v1/cycles/", drives_api_views.list_cycles),
    path("api/v1/companies/", companies_api_views.list_companies),
    path("api/v1/companies/proposals/", companies_api_views.propose_company),
    path("api/v1/companies/<slug:slug>/", companies_api_views.company_detail),
    path("api/v1/experiences/", experiences_api_views.experiences_collection),
    path("api/v1/resources/", resources_api_views.resources_collection),
    path("api/v1/reviews/", reviews_api_views.reviews_collection),
    path("api/v1/workspace/", workspace_api_views.workspace_overview),
    path("api/v1/workspace/tasks/", workspace_api_views.workspace_create_task),
    path("api/v1/workspace/tasks/<int:task_id>/", workspace_api_views.workspace_task_detail),
    path("api/v1/workspace/bookmarks/toggle/", workspace_api_views.workspace_toggle_bookmark),
    path("api/v1/workspace/reminders/send/", workspace_api_views.workspace_send_reminder),
    path("api/v1/workspace/reminders/dispatch/", workspace_api_views.dispatch_scheduled_reminders),
    path("api/v1/moderation/reports/", moderation_api_views.moderation_reports_collection),
    path("api/v1/moderation/reports/<int:report_id>/resolve/", moderation_api_views.moderation_resolve_report),
    path("api/v1/moderation/revisions/", moderation_api_views.moderation_revisions_collection),
    path("api/v1/moderation/revisions/<int:revision_id>/resolve/", moderation_api_views.moderation_resolve_revision),
    path("api/v1/admin/auth/login/", admin_auth_views.admin_login),
    path("api/v1/admin/auth/logout/", admin_auth_views.admin_logout),
    path("api/v1/admin/auth/me/", admin_auth_views.admin_me),
    path("api/v1/admin/overview/", users_api_views.admin_dashboard_summary),
    path("api/v1/admin/companies/", companies_api_views.admin_companies_collection),
    path("api/v1/admin/companies/<int:company_id>/", companies_api_views.admin_company_detail),
    path("api/v1/admin/drives/", drives_api_views.admin_drives_collection),
    path("api/v1/admin/drives/<int:drive_id>/", drives_api_views.admin_drive_detail),
    path("api/v1/admin/drives/<int:drive_id>/roles/", drives_api_views.admin_create_job_role),
    path("api/v1/admin/roles/<int:role_id>/", drives_api_views.admin_role_detail),
    path("api/v1/admin/roles/<int:role_id>/rounds/", drives_api_views.admin_create_round),
    path("api/v1/admin/rounds/<int:round_id>/", drives_api_views.admin_round_detail),
    path("api/v1/admin/moderation/items/", moderation_api_views.admin_moderation_items),
    path("api/v1/admin/moderation/<str:item_type>/<int:item_id>/", moderation_api_views.admin_moderate_item),
    path("api/v1/admin/programmes/", universities_api_views.admin_create_programme),
    path("api/v1/admin/cycles/", drives_api_views.admin_create_cycle),
    path("api/v1/admin/cycles/<int:cycle_id>/set-current/", drives_api_views.admin_set_current_cycle),
    path("api/v1/admin/users/", users_api_views.admin_users_directory),
    path("api/v1/admin/users/<int:user_id>/", users_api_views.admin_user_detail),
    path("api/v1/admin/users/<int:user_id>/academic/", users_api_views.admin_update_user_academic),
    path("api/v1/admin/users/<int:user_id>/ban/", users_api_views.admin_toggle_ban_v2),
    path("api/v1/admin/users/<int:user_id>/moderator/", users_api_views.admin_toggle_moderator),
    path("api/v1/admin/users/<int:user_id>/name/", views.admin_correct_name),
    path("django-admin/", admin.site.urls),
]
