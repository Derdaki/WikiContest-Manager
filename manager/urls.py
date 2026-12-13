from django.urls import path
from django.views.generic import RedirectView

from contests import access, appeals
from contests import views as v

urlpatterns = [
    path("", v.public),
    path("info/<str:section>/", v.public),
    path("health/", v.health),
    path("language/<str:lang>/", v.language),
    path("login/", access.begin),
    path("oauth/callback/", access.callback),
    path("logout/", access.leave),
    path("appeals/<int:pk>/", appeals.appeals, name="appeals"),
    path("contests/", v.directory),
    path("new/", v.setup),
    path("c/<int:pk>/", RedirectView.as_view(url="overview/")),
    path("c/<int:pk>/control/", v.control),
    path("c/<int:pk>/rules/", v.policy),
    path("c/<int:pk>/review/", v.review),
    path("c/<int:pk>/parser/<int:sid>/", v.parser),
    path("c/<int:pk>/<str:section>/", v.desk, name="desk"),
    path("api/v1/<int:pk>/<str:section>/", v.output),
    path("export/<int:pk>/<str:section>.<str:fmt>", v.output),
]
