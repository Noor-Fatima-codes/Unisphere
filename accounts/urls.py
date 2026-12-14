from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('attendance/', views.attendance, name='attendance'),
    path('enrollment/', views.enrollment, name='enrollment'),
    path('finance/', views.finance, name='finance'),
    path('results/', views.results, name='results'),
    path('assignments/', views.assignments, name='assignments'),
    path('schedule/', views.schedule, name='schedule'),
    path('announcements/', views.announcements, name='announcements'),
    path('exams/', views.exams, name='exams'),
    path('scholarships/', views.scholarships, name='scholarships'),
    path('requests/', views.requests, name='requests'),
    path('internships/', views.internships, name='internships'),
    path('campus-life/', views.campus_life, name='campus_life'),
    path('e-voting/', views.evoting, name='evoting'),
    path('fyp/', views.fyp, name='fyp'),
    path('obe/', views.obe, name='obe'),
    path('profile/', views.profile, name='profile'),
    path(
        'password/',
        auth_views.PasswordChangeView.as_view(
            template_name='password_change.html',
            success_url='/profile/?password=changed',
        ),
        name='password_change',
    ),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]