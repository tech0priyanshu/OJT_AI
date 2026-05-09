from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_paper, name='upload'),
    path('papers/<uuid:paper_id>/', views.paper_detail, name='paper_detail'),
    path('papers/<uuid:paper_id>/qa/', views.paper_qa, name='paper_qa'),
    path('papers/<uuid:paper_id>/delete/', views.delete_paper, name='delete_paper'),
]
