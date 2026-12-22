from django.contrib import admin
from django.utils.html import format_html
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
    SurveyResponse, SurveyAnswer, ScheduleImage, LeaveDocument,
    ExamTimetableImage, PLO, FacultyMember, CampusMapImage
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
admin.site.register(ExamTimetableImage)
admin.site.register(PLO)

class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ('student', 'request_type', 'status', 'requested_on')
    list_filter = ('request_type', 'status')
    search_fields = ('student__reg_no', 'student__user__username')
    readonly_fields = ('student_details',)
    fields = ('student', 'student_details', 'request_type', 'reason',
              'date_from', 'date_to', 'institution', 'country', 'semesters',
              'current_semester', 'phone', 'address', 'supporting_doc',
              'status', 'remarks', 'letter')

    def student_details(self, obj):
        if not obj.pk:
            return '-'
        s = obj.student
        return format_html(
            '<b>Name:</b> {}<br><b>Registration No:</b> {}<br><b>Father Name:</b> {}<br>'
            '<b>Program:</b> {}<br><b>CGPA:</b> {}<br><b>Semester:</b> {}',
            s.user.get_full_name() or s.user.username, s.reg_no,
            s.father_name or '-', s.program, s.cgpa, s.semester)
    student_details.short_description = 'Student details'


admin.site.register(ServiceRequest, ServiceRequestAdmin)

@admin.register(FacultyMember)
class FacultyMemberAdmin(admin.ModelAdmin):
    list_display = ('name', 'designation', 'department', 'email')
    search_fields = ('name', 'email', 'department')

@admin.register(CampusMapImage)
class CampusMapImageAdmin(admin.ModelAdmin):
    list_display = ('title', 'order')