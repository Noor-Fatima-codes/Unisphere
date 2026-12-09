from django.contrib import admin
from .models import (
    Student, Course, Enrollment, Attendance, Fee, Result,
    Assignment, Submission, ClassSession, Announcement, Exam,
    Scholarship, ScholarshipApplication,ServiceRequest
)

admin.site.register(Student)
admin.site.register(Course)
admin.site.register(Enrollment)
admin.site.register(Attendance)
admin.site.register(Fee)
admin.site.register(Result)
admin.site.register(Assignment)
admin.site.register(Submission)
admin.site.register(ClassSession)
admin.site.register(Announcement)
admin.site.register(Exam)
admin.site.register(Scholarship)
admin.site.register(ScholarshipApplication)
admin.site.register(ServiceRequest)