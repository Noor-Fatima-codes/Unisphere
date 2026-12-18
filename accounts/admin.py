from django.contrib import admin
from .models import (
    Student, Course, Enrollment, Attendance, Fee, Result,
    Assignment, Submission, ClassSession, Announcement, Exam,
    Scholarship, ScholarshipApplication, ServiceRequest,
    Internship, InternshipApplication,
    Society, SocietyMembership, CampusEvent, EventRegistration,
    Election, Candidate, Vote,
    FYPProject, FYPMilestone,
    CLO, CLOScore, Address, 
    EmailContact, PhoneContact, EmergencyContact,
    Refund, TeachingEvaluation, Survey, SurveyQuestion, 
    SurveyResponse, SurveyAnswer, ScheduleImage, LeaveDocument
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
admin.site.register(Internship)
admin.site.register(InternshipApplication)
admin.site.register(Society)
admin.site.register(SocietyMembership)
admin.site.register(CampusEvent)
admin.site.register(EventRegistration)
admin.site.register(Election)
admin.site.register(Candidate)
admin.site.register(Vote)
admin.site.register(FYPProject)
admin.site.register(FYPMilestone)
admin.site.register(CLO)
admin.site.register(CLOScore)
admin.site.register(Address)
admin.site.register(EmailContact)
admin.site.register(PhoneContact)
admin.site.register(EmergencyContact)
admin.site.register(Refund)
class SurveyQuestionInline(admin.TabularInline):
    model = SurveyQuestion
    extra = 3


class SurveyAdmin(admin.ModelAdmin):
    inlines = [SurveyQuestionInline]


admin.site.register(Survey, SurveyAdmin)
admin.site.register(TeachingEvaluation)
admin.site.register(SurveyResponse)
admin.site.register(SurveyAnswer)
admin.site.register(ScheduleImage)
admin.site.register(LeaveDocument)