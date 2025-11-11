from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('',views.index,name="index"),
    path('login/', views.login_view, name='login'),
    path('admin_block/', views.admin_block, name='admin_block'),
    path('user_block/', views.user_block, name='user_block'),
    path('calificaciones/', views.calificaciones, name='calificaciones'),
    path('carga_factor/', views.carga_factor, name='carga_factor'),
    path('logout/', views.logout_view, name='logout'),
    
    
]