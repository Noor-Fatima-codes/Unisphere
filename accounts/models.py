from django.db import models
from django.contrib.auth.models import User


class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    reg_no = models.CharField(max_length=30, unique=True)
    program = models.CharField(max_length=100, default='BS Artificial Intelligence')
    semester = models.PositiveSmallIntegerField(default=1)
    cgpa = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    STATUS_CHOICES = [
        ('active', 'Active Student'),
        ('completed', 'Completed Program'),
        ('suspended', 'Suspended'),
    ]
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    admit_term = models.CharField(max_length=50, blank=True)
    advisor_name = models.CharField(max_length=100, blank=True)
    advisor_email = models.EmailField(blank=True)
    RELATION_CHOICES = [('D/O', 'Daughter of'), ('S/O', 'Son of')]
    father_name = models.CharField(max_length=100, blank=True)
    relation = models.CharField(max_length=3, choices=RELATION_CHOICES, default='D/O')
    department = models.CharField(max_length=150, default='Department of Computing & Innovation')
    program_years = models.PositiveSmallIntegerField(default=4)
    session = models.CharField(max_length=20, blank=True)
    nationality = models.CharField(max_length=60, blank=True)
    ethnicity = models.CharField(max_length=60, blank=True)

    @property
    def semester_ordinal(self):
        n = self.semester
        if 10 <= n % 100 <= 20:
            suffix = 'th'
        else:
            suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
        return f"{n}{suffix}"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.reg_no})"


class Course(models.Model):
    code = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=150)
    credit_hours = models.PositiveSmallIntegerField(default=3)
    semester = models.PositiveSmallIntegerField(default=1)

    def __str__(self):
        return f"{self.code} - {self.name}"


class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    semester = models.PositiveSmallIntegerField(default=1)
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.student.reg_no} -> {self.course.code}"


class Attendance(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE)
    date = models.DateField()
    present = models.BooleanField(default=True)

    COMPONENT_CHOICES = [
        ('lecture', 'Lecture'),
        ('lab', 'Lab'),
    ]
    component = models.CharField(max_length=10, choices=COMPONENT_CHOICES, default='lecture')

    def __str__(self):
        return f"{self.enrollment} | {self.date} | {'P' if self.present else 'A'}"


class Fee(models.Model):
    METHOD_CHOICES = [
        ('bank', 'Bank Transfer'),
        ('card', 'Debit / Credit Card'),
        ('jazzcash', 'JazzCash'),
        ('easypaisa', 'Easypaisa'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    paid = models.BooleanField(default=False)
    paid_on = models.DateField(null=True, blank=True)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, blank=True)
    transaction_id = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return f"{self.student.reg_no} | {self.title} | {'Paid' if self.paid else 'Unpaid'}"


def grade_from_marks(total):
    if total >= 85:
        return 'A', 4.00
    if total >= 80:
        return 'A-', 3.67
    if total >= 75:
        return 'B+', 3.33
    if total >= 70:
        return 'B', 3.00
    if total >= 65:
        return 'B-', 2.67
    if total >= 61:
        return 'C+', 2.33
    if total >= 58:
        return 'C', 2.00
    if total >= 50:
        return 'D', 1.00
    return 'F', 0.00


class Result(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE)
    sessional = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # out of 50
    final = models.DecimalField(max_digits=5, decimal_places=2, default=0)      # out of 50

    @property
    def total(self):
        return float(self.sessional + self.final)

    @property
    def grade(self):
        return grade_from_marks(self.total)[0]

    @property
    def grade_points(self):
        return grade_from_marks(self.total)[1]

    def __str__(self):
        return f"{self.enrollment} | {self.total}"

class Assignment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateField()
    total_marks = models.PositiveSmallIntegerField(default=10)

    def __str__(self):
        return f"{self.course.code} | {self.title}"


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    file = models.FileField(upload_to='submissions/')
    submitted_on = models.DateTimeField(auto_now=True)
    marks_obtained = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ('assignment', 'student')

    def __str__(self):
        return f"{self.student.reg_no} -> {self.assignment.title}"



class ClassSession(models.Model):
    DAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
    ]

    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    day = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    room = models.CharField(max_length=50)
    teacher = models.CharField(max_length=100, blank=True)
    COMPONENT_CHOICES = [
        ('lecture', 'Lecture'),
        ('lab', 'Lab'),
    ]
    component = models.CharField(max_length=10, choices=COMPONENT_CHOICES, default='lecture')

    class Meta:
        ordering = ['day', 'start_time']

    def __str__(self):
        return f"{self.course.code} | {self.get_day_display()} {self.start_time:%H:%M}"


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField()
    posted_on = models.DateTimeField(auto_now_add=True)
    important = models.BooleanField(default=False)

    class Meta:
        ordering = ['-posted_on']

    def __str__(self):
        return self.title


class Exam(models.Model):
    TYPE_CHOICES = [('mid', 'Mid-term'), ('final', 'Final'), ('quiz', 'Quiz')]

    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    exam_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='mid')
    date = models.DateField()
    start_time = models.TimeField()
    room = models.CharField(max_length=50)
    total_marks = models.PositiveSmallIntegerField(default=50)

    class Meta:
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"{self.course.code} | {self.get_exam_type_display()} | {self.date}"


class Scholarship(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    min_cgpa = models.DecimalField(max_digits=3, decimal_places=2, default=3.00)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    deadline = models.DateField()

    class Meta:
        ordering = ['deadline']

    def __str__(self):
        return self.name


class ScholarshipApplication(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    scholarship = models.ForeignKey(Scholarship, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    applied_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('scholarship', 'student')

    def __str__(self):
        return f"{self.student.reg_no} -> {self.scholarship.name} ({self.status})"

class ServiceRequest(models.Model):
    TYPE_CHOICES = [
        ('leave', 'Leave of Absence'),
        ('exchange', 'Exchange Program'),
        ('freeze', 'Degree Freeze'),
        ('noc', 'No Objection Certificate (NOC)'),
        ('transcript', 'Official Transcript'),
        ('bonafide', 'Bonafide Certificate'),
        ('character', 'Character Certificate'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    request_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    remarks = models.CharField(max_length=255, blank=True)
    requested_on = models.DateTimeField(auto_now_add=True)

    date_from = models.DateField(null=True, blank=True)
    date_to = models.DateField(null=True, blank=True)
    institution = models.CharField(max_length=150, blank=True)
    country = models.CharField(max_length=80, blank=True)
    semesters = models.PositiveSmallIntegerField(null=True, blank=True)
    current_semester = models.PositiveSmallIntegerField(null=True, blank=True)
    phone = models.CharField(max_length=25, blank=True)
    address = models.CharField(max_length=255, blank=True)
    supporting_doc = models.FileField(upload_to='request_docs/', blank=True)
    letter = models.FileField(upload_to='request_letters/', blank=True)

    class Meta:
        ordering = ['-requested_on']

    def __str__(self):
        return f"{self.student.reg_no} | {self.get_request_type_display()} | {self.status}"

class Internship(models.Model):
    company = models.CharField(max_length=150)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=100, default='Remote')
    stipend = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deadline = models.DateField()

    class Meta:
        ordering = ['deadline']

    def __str__(self):
        return f"{self.company} | {self.title}"


class InternshipApplication(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    internship = models.ForeignKey(Internship, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    cover_note = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    applied_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('internship', 'student')

    def __str__(self):
        return f"{self.student.reg_no} -> {self.internship.title} ({self.status})"


class Society(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    president = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'societies'

    def __str__(self):
        return self.name


class SocietyMembership(models.Model):
    society = models.ForeignKey(Society, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    joined_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('society', 'student')

    def __str__(self):
        return f"{self.student.reg_no} in {self.society.name}"


class CampusEvent(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    society = models.ForeignKey(Society, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    venue = models.CharField(max_length=100)

    class Meta:
        ordering = ['date', 'start_time']

    def __str__(self):
        return f"{self.title} | {self.date}"


class EventRegistration(models.Model):
    event = models.ForeignKey(CampusEvent, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    registered_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('event', 'student')

    def __str__(self):
        return f"{self.student.reg_no} -> {self.event.title}"

class Election(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.title


class Candidate(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    manifesto = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.election.title})"


class Vote(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE)
    voted_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('election', 'student')

    def __str__(self):
        return f"{self.student.reg_no} voted in {self.election.title}"

class FYPProject(models.Model):
    STATUS_CHOICES = [
        ('proposed', 'Proposed'),
        ('approved', 'Approved'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    supervisor = models.CharField(max_length=100, blank=True)
    members = models.ManyToManyField(Student)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='proposed')
    remarks = models.CharField(max_length=255, blank=True)
    created_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.status})"


class FYPMilestone(models.Model):
    project = models.ForeignKey(FYPProject, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    due_date = models.DateField()
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ['due_date']

    def __str__(self):
        return f"{self.project.title} | {self.title}"


class CLO(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    code = models.CharField(max_length=10)  # e.g. CLO1
    description = models.CharField(max_length=255)
    plo = models.CharField(max_length=10)  # e.g. PLO1

    class Meta:
        ordering = ['course__code', 'code']
        unique_together = ('course', 'code')

    def __str__(self):
        return f"{self.course.code} | {self.code} -> {self.plo}"


class CLOScore(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE)
    clo = models.ForeignKey(CLO, on_delete=models.CASCADE)
    marks_obtained = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    total_marks = models.DecimalField(max_digits=5, decimal_places=2, default=10)

    class Meta:
        unique_together = ('enrollment', 'clo')

    def __str__(self):
        return f"{self.enrollment} | {self.clo.code} | {self.marks_obtained}/{self.total_marks}"

class Address(models.Model):
    TYPE_CHOICES = [('home', 'Home Address'), ('mailing', 'Mailing Address')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    address_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='home')
    line1 = models.CharField(max_length=150)
    line2 = models.CharField(max_length=150, blank=True)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80, blank=True)
    postal_code = models.CharField(max_length=15, blank=True)
    current = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.student.reg_no} | {self.address_type} | {self.city}"


class EmailContact(models.Model):
    TYPE_CHOICES = [('campus', 'Campus'), ('home', 'Home')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    email = models.EmailField()
    email_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='home')
    preferred = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.reg_no} | {self.email}"


class PhoneContact(models.Model):
    TYPE_CHOICES = [('mobile', 'Mobile'), ('home', 'Home')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    number = models.CharField(max_length=25)
    phone_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='mobile')
    preferred = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.reg_no} | {self.number}"


class EmergencyContact(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    relationship = models.CharField(max_length=50, blank=True)
    phone = models.CharField(max_length=25)
    preferred = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student.reg_no} | {self.name}"


class Refund(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee = models.ForeignKey(Fee, on_delete=models.CASCADE)
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    remarks = models.CharField(max_length=255, blank=True)
    requested_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.reg_no} | {self.fee.title} | {self.status}"

class TeachingEvaluation(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE)
    content = models.PositiveSmallIntegerField()
    delivery = models.PositiveSmallIntegerField()
    punctuality = models.PositiveSmallIntegerField()
    support = models.PositiveSmallIntegerField()
    comments = models.TextField(blank=True)
    submitted_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.enrollment} | evaluation"


class Survey(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    deadline = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['deadline']

    def __str__(self):
        return self.title


class SurveyQuestion(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name='questions')
    text = models.CharField(max_length=255)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return self.text


class SurveyResponse(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    comments = models.TextField(blank=True)
    submitted_on = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ('survey', 'student')

    def __str__(self):
        return f"{self.student.reg_no} -> {self.survey.title}"


class SurveyAnswer(models.Model):
    response = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(SurveyQuestion, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()

    def __str__(self):
        return f"{self.question} = {self.rating}"

class ScheduleImage(models.Model):
    title = models.CharField(max_length=150)
    image = models.ImageField(upload_to='schedules/')
    uploaded_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_on']

    def __str__(self):
        return self.title

class LeaveDocument(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date_from = models.DateField()
    date_to = models.DateField()
    remarks = models.TextField(blank=True)
    document = models.FileField(upload_to='leave_docs/')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    admin_remarks = models.CharField(max_length=255, blank=True)
    submitted_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.reg_no} | {self.date_from} to {self.date_to} | {self.status}"


class ExamTimetableImage(models.Model):
    title = models.CharField(max_length=150)
    image = models.ImageField(upload_to='exam_timetables/')
    uploaded_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_on']

    def __str__(self):
        return self.title  


class PLO(models.Model):
    code = models.CharField(max_length=10, unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.code} - {self.description}"

class FacultyMember(models.Model):
    name = models.CharField(max_length=120)
    designation = models.CharField(max_length=100)
    department = models.CharField(max_length=100, blank=True)
    email = models.EmailField()
    office = models.CharField(max_length=100, blank=True)
    office_hours = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

class CampusMapImage(models.Model):
    title = models.CharField(max_length=100)          # e.g. Ground Floor, Block A
    image = models.ImageField(upload_to='campus_maps/')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'title']

    def __str__(self):
        return self.title