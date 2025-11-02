from django.urls import path
from rental import views

urlpatterns = [
    path('', views.api_root),
    path('offers/', views.OfferList.as_view(), name='offers'),
    path('offers/<int:pk>/', views.OfferDetail.as_view(), name='offer-detail'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('delete-account/', views.DeleteAccountView.as_view(), name='delete-account'),
]