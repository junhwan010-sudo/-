from django.urls import path
from . import views

app_name = 'lottery'

urlpatterns = [
      path('', views.index, name='index'),
      path('purchase/', views.purchase, name='purchase'),
      path('my-tickets/', views.my_tickets, name='my_tickets'),
      path('winning/', views.check_winning, name='check_winning_latest'),
      path('winning/<int:round_no>/', views.check_winning,name='check_winning'),
    # 관리자
      path('manage/', views.admin_dashboard, name='admin_dashboard'),
      path('manage/round/new/', views.admin_create_round, name='admin_create_round'),
      path('manage/round/<int:round_no>/sales/', views.admin_sales, name='admin_sales'),
      path('manage/round/<int:round_no>/draw/', views.admin_draw, name='admin_draw'),
      path('manage/round/<int:round_no>/results/', views.admin_results, name='admin_results'),
  ]