from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('search/', views.flight_search, name='flight_search'),
    path("", views.index, name="index"),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('weather/', views.get_weather, name='weather'),
    path('contacts/', views.contacts_view, name='contacts'),
    path('sos/', views.sos, name='sos'),
    path('traffic-details/', views.traffic_details, name='traffic_details'),
    path('contacts/delete/<int:contact_id>/', views.delete_contact, name='delete_contact'),
]