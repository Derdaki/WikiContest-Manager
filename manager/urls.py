from django.urls import path
from django.views.generic import RedirectView

from contests import access, appeals, builder, insights, quick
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
    path("analyze/", quick.quick, name="quick"),
    path("demo/", insights.demo),
    path("c/<int:pk>/analysis/", quick.queue),
    path("c/<int:pk>/progress/", quick.progress),
    path("c/<int:pk>/bulk/", quick.bulk),
    path("c/<int:pk>/configuration/", quick.config),
    path("c/<int:pk>/", RedirectView.as_view(url="overview/")),
    path("c/<int:pk>/control/", v.control),
    path("c/<int:pk>/rules/", v.policy),
    path("c/<int:pk>/builder/", builder.builder, name="builder"),
    path("c/<int:pk>/review/", v.review),
    path("c/<int:pk>/parser/<int:sid>/", v.parser),
    path("c/<int:pk>/<str:section>/", v.desk, name="desk"),
    path("api/v1/<int:pk>/<str:section>/", v.output),
    path("export/<int:pk>/<str:section>.<str:fmt>", v.output),
]
