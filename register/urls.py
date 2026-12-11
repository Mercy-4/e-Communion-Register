from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register', views.register_user, name='register'),
    path('login', auth_views.LoginView.as_view(template_name='register/login.html'), name='login'),
    path('logout', auth_views.LogoutView.as_view(), name='logout'),
    path('member', views.member_dashboard, name='member_dashboard'),
    path('elder', views.elder_dashboard, name='elder_dashboard'),
    path('offering/stk-push', views.send_communion_offering, name='send_offering'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
]
