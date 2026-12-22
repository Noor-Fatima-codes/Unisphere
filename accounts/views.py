import uuid
import secrets
import time
import re

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.mail import send_mail, EmailMessage
from django.db.models import Q
from django.utils.dateparse import parse_date
from django.urls import reverse
from .models import Address, EmailContact, PhoneContact, EmergencyContact

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import (
    Student, Course, Enrollment, Attendance, Fee, Result,
    Assignment, Submission, ClassSession, Announcement, Exam,
    Scholarship, ScholarshipApplication, ServiceRequest, Internship, InternshipApplication, Society, SocietyMembership, CampusEvent, EventRegistration, Election,
    Candidate, Vote, FYPProject, FYPMilestone, CLO, CLOScore, PLO, Refund,
    TeachingEvaluation, Survey, SurveyQuestion, SurveyResponse, SurveyAnswer,
    ScheduleImage, LeaveDocument, ExamTimetableImage, Address, PhoneContact,
    FacultyMember, CampusMapImage
)

@login_required
def contact(request):
    q = request.GET.get('q', '').strip()
    faculty = FacultyMember.objects.all()
    if q:
        faculty = faculty.filter(Q(name__icontains=q) |
                                 Q(designation__icontains=q) |
                                 Q(department__icontains=q))
    return render(request, 'contact.html', {'faculty': faculty, 'q': q})


def _send_exchange_email(request, student):
    post = request.POST
    name = post.get('name', '').strip()
    email = post.get('email', '').strip()
    cms_no = post.get('cms_no', '').strip()
    if not (name and email and cms_no):
        messages.error(request, 'Please fill in your name, email and CMS number.')
        return redirect(f'{request.path}?apply=exchange')

    roll_no = post.get('roll_no', '').strip()
    details = [
        ('Name', name), ('Roll No', roll_no), ('CMS No', cms_no),
        ('Semester', post.get('semester', '').strip()),
        ('CGPA', post.get('cgpa', '').strip()),
        ('Department', post.get('department', '').strip()),
        ('Program', post.get('program', '').strip()),
        ('Email', email),
    ]
    message = post.get('message', '').strip()
    body = (
        "Dear Mam Ayesha,\n\n"
        "I am a student of Riphah International University, Sahiwal, and I would like "
        "to apply for the Exchange Program.\n\n"
        + '\n'.join(f'{k}: {v}' for k, v in details)
        + f"\n\n{message}\n\nRegards,\n{name}"
    )
    try:
        EmailMessage(
            f'Exchange Program Application - {name} ({roll_no})', body,
            to=[settings.EXCHANGE_COORDINATOR_EMAIL], reply_to=[email],
        ).send()
    except Exception as exc:
        messages.error(request, f'The email could not be sent ({exc}).')
        return redirect(f'{request.path}?apply=exchange')

    ServiceRequest.objects.create(
        student=student, request_type='exchange',
        reason=message or 'Exchange program email sent.')
    return redirect(f'{request.path}?sent=1')

@login_required
def dashboard(request):
    student = Student.objects.filter(user=request.user).first()
    attendance_percent = 0
    enrolled_count = 0
    fee_status = 'N/A'
    deadlines = []

    if student:
        enrollments = Enrollment.objects.filter(student=student)
        enrolled_count = enrollments.count()
        records = Attendance.objects.filter(enrollment__in=enrollments)
        total = records.count()
        present = records.filter(present=True).count()
        if total:
            attendance_percent = round(present * 100 / total)

        fees = Fee.objects.filter(student=student)
        if fees.exists():
            fee_status = 'Due' if fees.filter(paid=False).exists() else 'Paid'

        course_ids = list(enrollments.values_list('course_id', flat=True))
        submitted_ids = Submission.objects.filter(student=student).values_list('assignment_id', flat=True)
        deadlines = (
            Assignment.objects.filter(course_id__in=course_ids, due_date__gte=timezone.localdate())
            .exclude(id__in=submitted_ids)
            .select_related('course')
            .order_by('due_date')[:5]
        )

    context = {
        'student': student,
        'attendance_percent': attendance_percent,
        'enrolled_count': enrolled_count,
        'fee_status': fee_status,
        'announcements': Announcement.objects.all()[:3],
        'deadlines': deadlines,
    }
    return render(request, 'dashboard.html', context)

    


@login_required
def attendance(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'percentage')

    if request.method == 'POST' and student:
        date_from = parse_date(request.POST.get('date_from', ''))
        date_to = parse_date(request.POST.get('date_to', ''))
        doc = request.FILES.get('document')
        if not (date_from and date_to and doc):
            messages.error(request, 'Please enter both dates and attach a file.')
        elif date_to < date_from:
            messages.error(request, 'The end date cannot be before the start date.')
        elif not doc.name.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
            messages.error(request, 'Only PDF, JPG or PNG files are allowed.')
        elif doc.size > 5 * 1024 * 1024:
            messages.error(request, 'The file must be smaller than 5 MB.')
        else:
            LeaveDocument.objects.create(
                student=student, date_from=date_from, date_to=date_to,
                remarks=request.POST.get('remarks', '').strip(), document=doc)
            messages.success(request, 'Your document has been submitted.')
        return redirect(f"{request.path}?tab=mc")

    context = {'student': student, 'tab': tab, 'today': timezone.localdate()}
    if student:
        enrollments = list(Enrollment.objects.filter(student=student, active=True).select_related('course'))
        teachers = {}
        for s in ClassSession.objects.filter(course_id__in=[e.course_id for e in enrollments]):
            if s.teacher:
                teachers.setdefault(s.course_id, s.teacher)
            rows = []
        for e in enrollments:
            for comp, comp_label in Attendance.COMPONENT_CHOICES:
                recs = Attendance.objects.filter(enrollment=e, component=comp)
                total = recs.count()
                if total == 0 and comp != 'lecture':
                    continue
                present = recs.filter(present=True).count()
                rows.append({
                    'course': e.course, 'component': comp_label,
                    'teacher': teachers.get(e.course_id),
                    'total': total, 'present': present, 'absent': total - present,
                    'percent': round(present * 100 / total, 1) if total else None,
                })
        context['rows'] = rows
        context['documents'] = LeaveDocument.objects.filter(student=student).order_by('-submitted_on')
    return render(request, 'attendance.html', context)



def _course_status(student):
    enrollments = Enrollment.objects.filter(student=student).order_by('id')
    results = {r.enrollment_id: r for r in Result.objects.filter(enrollment__in=enrollments)}
    status = {}
    for e in enrollments:
        r = results.get(e.id)
        if r:
            status[e.course_id] = ('failed', r.grade) if r.grade == 'F' else ('passed', r.grade)
        elif e.active:
            status[e.course_id] = ('current', None)
    return status


@login_required
def enrollment(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'search')

    if request.method == 'POST' and student:
        action = request.POST.get('action')
        status = _course_status(student)

        if action == 'enroll':
            tab = 'search'
            course = Course.objects.filter(id=request.POST.get('course_id')).first()
            current = Enrollment.objects.filter(student=student, active=True).select_related('course')
            if not course:
                messages.error(request, 'Course not found.')
            else:
                state = status.get(course.id, (None, None))[0]
                used = sum(e.course.credit_hours for e in current if e.course_id != course.id)
                if state in ('current', 'passed'):
                    messages.error(request, 'You cannot enroll in this course again.')
                elif used + course.credit_hours > CREDIT_LIMIT:
                    messages.error(request, f'Credit hour limit ({CREDIT_LIMIT}) exceeded.')
                else:
                    Enrollment.objects.filter(student=student, course=course).update(active=False)
                    Enrollment.objects.create(student=student, course=course, semester=student.semester)
                    if state == 'failed':
                        messages.success(request, f'You have enrolled to retake {course.code}.')
                    else:
                        messages.success(request, f'You have enrolled in {course.code}.')

        elif action == 'drop':
            tab = 'drop'
            e = Enrollment.objects.filter(id=request.POST.get('enrollment_id'),
                                          student=student, active=True).first()
            if e and not Result.objects.filter(enrollment=e).exists():
                code = e.course.code
                e.delete()
                messages.success(request, f'{code} has been dropped.')
            else:
                messages.error(request, 'This class cannot be dropped.')

        return redirect(f"{request.path}?tab={tab}")

    context = {'student': student, 'tab': tab, 'limit': CREDIT_LIMIT}
    if student:
        status = _course_status(student)
        current = list(Enrollment.objects.filter(student=student, active=True).select_related('course'))
        used = sum(e.course.credit_hours for e in current)

        q = request.GET.get('q', '').strip()
        courses = Course.objects.all()
        if q:
            courses = courses.filter(Q(code__icontains=q) | Q(name__icontains=q))

        roadmap = {}
        for c in Course.objects.order_by('semester', 'code'):
            st, grade = status.get(c.id, (None, None))
            roadmap.setdefault(c.semester, []).append({'course': c, 'state': st, 'grade': grade})

        context.update({
            'q': q,
            'search_rows': [{'course': c, 'state': status.get(c.id, (None, None))[0]}
                            for c in courses.order_by('semester', 'code')],
            'roadmap': sorted(roadmap.items()),
            'current': [{'e': e, 'grade': status.get(e.course_id, (None, None))[1],
                         'state': status.get(e.course_id, (None, None))[0]} for e in current],
            'used': used,
            'remaining': CREDIT_LIMIT - used,
            'sessions': ClassSession.objects.filter(
                course_id__in=[e.course_id for e in current]
            ).select_related('course').order_by('course__code', 'start_time'),
            'images': ScheduleImage.objects.all(),
        })
    return render(request, 'enrollment.html', context)

@login_required
def finance(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'summary')

    if request.method == 'POST' and student:
        action = request.POST.get('action')

        if action == 'pay':
            tab = 'pay'
            fee = Fee.objects.filter(id=request.POST.get('fee_id'), student=student, paid=False).first()
            method = request.POST.get('method')
            if fee and method in dict(Fee.METHOD_CHOICES):
                fee.paid = True
                fee.paid_on = timezone.localdate()
                fee.method = method
                fee.transaction_id = 'TXN' + uuid.uuid4().hex[:10].upper()
                fee.save()
                messages.success(request, f"Payment received. Transaction ID: {fee.transaction_id}")
            else:
                messages.error(request, 'Please select a valid payment method.')

        elif action == 'refund':
            tab = 'refunds'
            fee = Fee.objects.filter(id=request.POST.get('fee_id'), student=student, paid=True).first()
            reason = request.POST.get('reason', '').strip()
            already = fee and Refund.objects.filter(fee=fee).exclude(status='rejected').exists()
            if fee and reason and not already:
                Refund.objects.create(student=student, fee=fee, reason=reason)
                messages.success(request, 'Refund request submitted.')
            elif already:
                messages.error(request, 'A refund request already exists for this payment.')
            else:
                messages.error(request, 'Please choose a payment and give a reason.')

        return redirect(f"{reverse('finance')}?tab={tab}")

    context = {'student': student, 'tab': tab}
    if student:
        today = timezone.localdate()
        fees = list(Fee.objects.filter(student=student).order_by('due_date'))
        unpaid = [{'fee': f, 'overdue': f.due_date < today} for f in fees if not f.paid]
        paid = [f for f in fees if f.paid]

        events = []
        for f in fees:
            events.append({'date': f.due_date, 'order': 0, 'desc': f.title, 'kind': 'Charge',
                           'debit': f.amount, 'credit': None})
            if f.paid:
                events.append({'date': f.paid_on or f.due_date, 'order': 1,
                               'desc': f"Payment: {f.title} ({f.get_method_display()})",
                               'kind': 'Payment', 'debit': None, 'credit': f.amount,
                               'ref': f.transaction_id})
        events.sort(key=lambda e: (e['date'], e['order']))
        balance = 0
        for e in events:
            balance += (e['debit'] or 0) - (e['credit'] or 0)
            e['balance'] = balance

        refunds = Refund.objects.filter(student=student).select_related('fee').order_by('-requested_on')
        blocked = set(refunds.exclude(status='rejected').values_list('fee_id', flat=True))
        context.update({
            'unpaid': unpaid,
            'paid': paid,
            'total_due': sum(f.amount for f in fees if not f.paid),
            'total_paid': sum(f.amount for f in paid),
            'methods': Fee.METHOD_CHOICES,
            'events': events,
            'refunds': refunds,
            'refundable': [f for f in paid if f.id not in blocked],
            'today': today,
        })
    return render(request, 'finance.html', context)

@login_required
def results(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'status')
    context = {'student': student, 'tab': tab, 'today': timezone.localdate()}

    if student:
        all_results = list(Result.objects.filter(enrollment__student=student)
                           .select_related('enrollment__course').order_by('enrollment__id'))
        latest = {}
        for r in all_results:
            latest[r.enrollment.course_id] = r.id
        semesters = {}
        for r in all_results:
            r.counted = latest[r.enrollment.course_id] == r.id
            semesters.setdefault(r.enrollment.semester, []).append(r)

        def summarize(items):
            counted = [r for r in items if r.counted]
            credits = sum(r.enrollment.course.credit_hours for r in counted)
            points = sum(r.grade_points * r.enrollment.course.credit_hours for r in counted)
            return credits, (round(points / credits, 2) if credits else None)

        blocks = []
        for sem in sorted(semesters):
            credits, gpa = summarize(semesters[sem])
            blocks.append({'semester': sem, 'results': semesters[sem], 'credits': credits, 'gpa': gpa})
        total_credits, cgpa = summarize(all_results)
        earned = sum(r.enrollment.course.credit_hours for r in all_results
                     if r.counted and r.grade != 'F')

        context.update({
            'blocks': blocks, 'cgpa': cgpa,
            'total_credits': total_credits, 'earned': earned,
        })
    return render(request, 'results.html', context)


@login_required
def assignments(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'assignments.html', {'student': None})

    today = timezone.localdate()
    enrolled_ids = Enrollment.objects.filter(student=student).values_list('course_id', flat=True)

    if request.method == 'POST':
        assignment = get_object_or_404(
            Assignment,
            id=request.POST.get('assignment_id'),
            course_id__in=enrolled_ids,
        )
        upload = request.FILES.get('file')

        if assignment.due_date < today:
            messages.error(request, "The deadline for this assignment has passed.")
        elif not upload:
            messages.error(request, "Please choose a file to upload.")
        else:
            Submission.objects.update_or_create(
                assignment=assignment,
                student=student,
                defaults={'file': upload},
            )
            messages.success(request, f"Your work for '{assignment.title}' was submitted.")
        return redirect('assignments')

    submissions = {s.assignment_id: s for s in Submission.objects.filter(student=student)}
    rows = []
    pending_count = 0

    for a in (
        Assignment.objects.filter(course_id__in=enrolled_ids)
        .select_related('course')
        .order_by('due_date')
    ):
        sub = submissions.get(a.id)
        if sub:
            status = 'submitted'
        elif a.due_date < today:
            status = 'overdue'
        else:
            status = 'pending'
            pending_count += 1
        rows.append({'assignment': a, 'submission': sub, 'status': status})

    context = {
        'student': student,
        'rows': rows,
        'pending_count': pending_count,
        'submitted_count': len(submissions),
    }
    return render(request, 'assignments.html', context)

@login_required
def profile(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'overview')

    if request.method == 'POST':
        action = request.POST.get('action')
        tab = request.POST.get('tab', 'overview')
        post = request.POST
        user = request.user

        if action == 'save_details':
            user.first_name = post.get('first_name', '').strip()
            user.last_name = post.get('last_name', '').strip()
            user.email = post.get('email', '').strip()
            user.save()
            messages.success(request, 'Your details have been updated.')

        elif student:
            pref = post.get('preferred') == 'on'

            if action == 'add_address':
                if post.get('line1', '').strip() and post.get('city', '').strip():
                    Address.objects.create(
                        student=student,
                        address_type=post.get('address_type', 'home'),
                        line1=post['line1'].strip(),
                        line2=post.get('line2', '').strip(),
                        city=post['city'].strip(),
                        state=post.get('state', '').strip(),
                        postal_code=post.get('postal_code', '').strip(),
                    )
                    messages.success(request, 'Address added.')
                else:
                    messages.error(request, 'Address line 1 and city are required.')

            elif action == 'add_email':
                if post.get('email', '').strip():
                    if pref:
                        EmailContact.objects.filter(student=student).update(preferred=False)
                    EmailContact.objects.create(
                        student=student, email=post['email'].strip(),
                        email_type=post.get('email_type', 'home'), preferred=pref)
                    messages.success(request, 'Email added.')
                else:
                    messages.error(request, 'Please enter an email address.')

            elif action == 'add_phone':
                if post.get('number', '').strip():
                    if pref:
                        PhoneContact.objects.filter(student=student).update(preferred=False)
                    PhoneContact.objects.create(
                        student=student, number=post['number'].strip(),
                        phone_type=post.get('phone_type', 'mobile'), preferred=pref)
                    messages.success(request, 'Phone number added.')
                else:
                    messages.error(request, 'Please enter a phone number.')

            elif action == 'add_emergency':
                if post.get('name', '').strip() and post.get('phone', '').strip():
                    if pref:
                        EmergencyContact.objects.filter(student=student).update(preferred=False)
                    EmergencyContact.objects.create(
                        student=student, name=post['name'].strip(),
                        relationship=post.get('relationship', '').strip(),
                        phone=post['phone'].strip(), preferred=pref)
                    messages.success(request, 'Emergency contact added.')
                else:
                    messages.error(request, 'Name and phone are required.')

            elif action == 'save_ethnicity':
                student.nationality = post.get('nationality', '').strip()
                student.ethnicity = post.get('ethnicity', '').strip()
                student.save()
                messages.success(request, 'Information saved.')

            elif action == 'delete':
                model = {'address': Address, 'email': EmailContact,
                         'phone': PhoneContact, 'emergency': EmergencyContact}.get(post.get('kind'))
                if model:
                    model.objects.filter(id=post.get('id'), student=student).delete()
                    messages.success(request, 'Entry removed.')

        return redirect(f"{reverse('profile')}?tab={tab}")

    context = {'student': student, 'tab': tab}
    if student:
        context.update({
            'home_addresses': Address.objects.filter(student=student, address_type='home'),
            'mailing_addresses': Address.objects.filter(student=student, address_type='mailing'),
            'emails': EmailContact.objects.filter(student=student),
            'phones': PhoneContact.objects.filter(student=student),
            'emergency_contacts': EmergencyContact.objects.filter(student=student),
        })
    return render(request, 'profile.html', context)


@login_required
def schedule(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'subject')
    course_id = request.GET.get('course', '')

    sessions = ClassSession.objects.select_related('course').order_by('course__code', 'start_time')
    if course_id.isdigit():
        sessions = sessions.filter(course_id=course_id)

    context = {
        'student': student, 'tab': tab,
        'courses': Course.objects.order_by('code'),
        'sessions': sessions, 'selected': course_id,
    }
    if student:
        mine = list(Enrollment.objects.filter(student=student, active=True)
                    .values_list('course_id', flat=True))
        context['my_sessions'] = (ClassSession.objects.filter(course_id__in=mine)
                                  .select_related('course').order_by('course__code', 'start_time'))
        context['images'] = ScheduleImage.objects.all()
    return render(request, 'schedule.html', context)


@login_required
def announcements(request):
    return render(request, 'announcements.html', {
        'announcements': Announcement.objects.all(),
    })

@login_required
def exams(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'timetable')
    today = timezone.localdate()
    context = {
        'student': student, 'tab': tab, 'today': today,
        'images': ExamTimetableImage.objects.all(),
    }
    if student:
        course_ids = list(Enrollment.objects.filter(student=student, active=True)
                          .values_list('course_id', flat=True))
        exam_list = (Exam.objects.filter(course_id__in=course_ids)
                     .select_related('course').order_by('date', 'start_time'))
        results = list(Result.objects.filter(enrollment__student=student)
                       .select_related('enrollment__course')
                       .order_by('enrollment__semester', 'enrollment__course__code'))
        credits = sum(r.enrollment.course.credit_hours for r in results)
        points = sum(r.grade_points * r.enrollment.course.credit_hours for r in results)
        context.update({
            'rows': [{'exam': x, 'days_left': (x.date - today).days} for x in exam_list],
            'results': results,
            'credits': credits,
            'gpa': round(points / credits, 2) if credits else None,
        })
    return render(request, 'exams.html', context) 


@login_required
def scholarships(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'scholarships.html', {'student': None})

    today = timezone.localdate()

    if request.method == 'POST':
        scholarship = get_object_or_404(Scholarship, id=request.POST.get('scholarship_id'))
        if scholarship.deadline < today:
            messages.error(request, "The deadline for this scholarship has passed.")
        elif student.cgpa < scholarship.min_cgpa:
            messages.error(request, "Your CGPA does not meet the requirement for this scholarship.")
        else:
            _, created = ScholarshipApplication.objects.get_or_create(
                scholarship=scholarship, student=student
            )
            if created:
                messages.success(request, f"You have applied for {scholarship.name}.")
            else:
                messages.info(request, "You have already applied for this scholarship.")
        return redirect('scholarships')

    applications = {
        a.scholarship_id: a for a in ScholarshipApplication.objects.filter(student=student)
    }
    rows = []
    for s in Scholarship.objects.all():
        rows.append({
            'scholarship': s,
            'application': applications.get(s.id),
            'eligible': student.cgpa >= s.min_cgpa,
            'expired': s.deadline < today,
        })

    return render(request, 'scholarships.html', {'student': student, 'rows': rows})

REQUEST_TILES = [
    ('leave', 'Apply for Leave of Absence', 'bi-calendar-x', '#2f6fb0'),
    ('exchange', 'Apply for Exchange Program', 'bi-globe-americas', '#2e8b57'),
    ('freeze', 'Apply for Degree Freeze', 'bi-snow', '#3a8fb7'),
    ('noc', 'No Objection Certificate (NOC)', 'bi-file-earmark-check', '#8e6b3a'),
    ('transcript', 'Official Transcript', 'bi-file-earmark-text', '#d98c1f'),
    ('bonafide', 'Bonafide Certificate', 'bi-mortarboard', '#7b4bb0'),
    ('character', 'Character Certificate', 'bi-person-badge', '#c0392b'),
    ('other', 'Other', 'bi-pencil-square', '#555555'),
]


def _to_date(value):
    try:
        return parse_date(value or '')
    except ValueError:
        return None


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@login_required
def requests(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'requests.html', {'student': None})

    titles = {k: t for k, t, _, _ in REQUEST_TILES}

    if request.method == 'POST':
        post = request.POST
        rtype = post.get('request_type')
        if rtype not in titles:
            messages.error(request, 'Invalid request type.')
            return redirect(request.path)
        if rtype == 'exchange':
            return _send_exchange_email(request, student)

        data = {
            'reason': post.get('reason', '').strip(),
            'phone': post.get('phone', '').strip(),
            'address': post.get('address', '').strip(),
            'institution': post.get('institution', '').strip(),
            'country': post.get('country', '').strip(),
            'date_from': _to_date(post.get('date_from')),
            'date_to': _to_date(post.get('date_to')),
            'semesters': _to_int(post.get('semesters')),
            'current_semester': _to_int(post.get('current_semester')),
        }

        error = None
        if not data['reason']:
            error = 'Please enter the reason / purpose.'
        elif rtype == 'leave' and (not data['date_from'] or not data['date_to']):
            error = 'Please select both dates.'
        elif rtype == 'leave' and data['date_to'] < data['date_from']:
            error = 'The end date cannot be before the start date.'
        elif rtype == 'exchange' and not (data['institution'] and data['country'] and data['semesters']):
            error = 'Please fill in the university, country and number of semesters.'
        elif rtype == 'freeze' and not data['semesters']:
            error = 'Please enter the number of semesters.'
        elif ServiceRequest.objects.filter(student=student, request_type=rtype,
                                           status='pending').exists():
            error = 'You already have a pending request of this type.'

        if error:
            messages.error(request, error)
            return redirect(f'{request.path}?apply={rtype}')

        obj = ServiceRequest(student=student, request_type=rtype, **data)
        if request.FILES.get('supporting_doc'):
            obj.supporting_doc = request.FILES['supporting_doc']
        obj.save()
        messages.success(request, 'Your request has been submitted.')
        return redirect(request.path)

    apply = request.GET.get('apply')
    if apply not in titles:
        apply = None

    phone = PhoneContact.objects.filter(student=student).order_by('-preferred', 'id').first()
    addr = Address.objects.filter(student=student, current=True).order_by('address_type', 'id').first()
    address_text = ''
    if addr:
        address_text = ', '.join(p for p in [addr.line1, addr.line2, addr.city, addr.state, addr.postal_code] if p)

    return render(request, 'requests.html', {
        'student': student,
        'tiles': REQUEST_TILES,
        'apply': apply,
        'apply_title': titles.get(apply),
        'my_requests': ServiceRequest.objects.filter(student=student),
        'default_phone': phone.number if phone else '',
        'default_address': address_text,
        'coordinator_email': getattr(settings, 'EXCHANGE_COORDINATOR_EMAIL', ''),
    })

@login_required
def internships(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'internships.html', {'student': None})

    today = timezone.localdate()

    if request.method == 'POST':
        internship = get_object_or_404(Internship, id=request.POST.get('internship_id'))
        if internship.deadline < today:
            messages.error(request, "The deadline for this internship has passed.")
        else:
            _, created = InternshipApplication.objects.get_or_create(
                internship=internship,
                student=student,
                defaults={'cover_note': request.POST.get('cover_note', '').strip()},
            )
            if created:
                messages.success(request, f"You have applied to {internship.company}.")
            else:
                messages.info(request, "You have already applied to this internship.")
        return redirect('internships')

    applications = {
        a.internship_id: a for a in InternshipApplication.objects.filter(student=student)
    }
    rows = []
    for i in Internship.objects.all():
        rows.append({
            'internship': i,
            'application': applications.get(i.id),
            'expired': i.deadline < today,
        })

    return render(request, 'internships.html', {'student': student, 'rows': rows})

@login_required
def campus_life(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'campus_life.html', {'student': None})

    today = timezone.localdate()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action in ('join', 'leave'):
            society = get_object_or_404(Society, id=request.POST.get('society_id'))
            if action == 'join':
                _, created = SocietyMembership.objects.get_or_create(society=society, student=student)
                if created:
                    messages.success(request, f"You joined {society.name}.")
                else:
                    messages.info(request, f"You are already a member of {society.name}.")
            else:
                SocietyMembership.objects.filter(society=society, student=student).delete()
                messages.warning(request, f"You left {society.name}.")

        elif action in ('register', 'cancel'):
            event = get_object_or_404(CampusEvent, id=request.POST.get('event_id'))
            if action == 'register':
                if event.date < today:
                    messages.error(request, "This event has already taken place.")
                else:
                    _, created = EventRegistration.objects.get_or_create(event=event, student=student)
                    if created:
                        messages.success(request, f"You registered for {event.title}.")
                    else:
                        messages.info(request, "You are already registered for this event.")
            else:
                EventRegistration.objects.filter(event=event, student=student).delete()
                messages.warning(request, f"Your registration for {event.title} was cancelled.")

        return redirect('campus_life')

    joined_ids = set(
        SocietyMembership.objects.filter(student=student).values_list('society_id', flat=True)
    )
    registered_ids = set(
        EventRegistration.objects.filter(student=student).values_list('event_id', flat=True)
    )

    societies = [
        {
            'society': s,
            'joined': s.id in joined_ids,
            'members': s.societymembership_set.count(),
        }
        for s in Society.objects.all()
    ]
    events = [
        {'event': e, 'registered': e.id in registered_ids}
        for e in CampusEvent.objects.filter(date__gte=today).select_related('society')
    ]

    return render(request, 'campus_life.html', {
        'student': student,
        'societies': societies,
        'events': events,
    })
@login_required
def evoting(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'evoting.html', {'student': None})

    today = timezone.localdate()

    if request.method == 'POST':
        election = get_object_or_404(Election, id=request.POST.get('election_id'))
        candidate = get_object_or_404(
            Candidate, id=request.POST.get('candidate_id'), election=election
        )
        if not (election.start_date <= today <= election.end_date):
            messages.error(request, "Voting for this election is not open.")
        elif Vote.objects.filter(election=election, student=student).exists():
            messages.info(request, "You have already voted in this election.")
        else:
            Vote.objects.create(election=election, student=student, candidate=candidate)
            messages.success(request, "Your vote has been recorded. Thank you for voting.")
        return redirect('evoting')

    voted_ids = set(Vote.objects.filter(student=student).values_list('election_id', flat=True))
    rows = []

    for e in Election.objects.all():
        if today < e.start_date:
            status = 'upcoming'
        elif today > e.end_date:
            status = 'closed'
        else:
            status = 'open'

        candidates = list(e.candidate_set.all())
        results = []
        if status == 'closed':
            total = Vote.objects.filter(election=e).count()
            for c in candidates:
                count = Vote.objects.filter(candidate=c).count()
                results.append({
                    'candidate': c,
                    'votes': count,
                    'percent': round(count * 100 / total) if total else 0,
                })
            results.sort(key=lambda r: r['votes'], reverse=True)

        rows.append({
            'election': e,
            'status': status,
            'voted': e.id in voted_ids,
            'candidates': candidates,
            'results': results,
        })

    return render(request, 'evoting.html', {'student': student, 'rows': rows})


@login_required
def fyp(request):
    student = Student.objects.filter(user=request.user).first()
    if not student:
        return render(request, 'fyp.html', {'student': None})

    project = FYPProject.objects.filter(members=student).first()

    if request.method == 'POST':
        if project:
            messages.info(request, "You already have an FYP project.")
        else:
            title = request.POST.get('title', '').strip()
            if not title:
                messages.error(request, "Please enter a project title.")
            else:
                project = FYPProject.objects.create(
                    title=title,
                    description=request.POST.get('description', '').strip(),
                    supervisor=request.POST.get('supervisor', '').strip(),
                )
                project.members.add(student)

                partner_reg = request.POST.get('partner_reg_no', '').strip()
                if partner_reg:
                    partner = Student.objects.filter(reg_no=partner_reg).exclude(id=student.id).first()
                    if partner and not FYPProject.objects.filter(members=partner).exclude(id=project.id).exists():
                        project.members.add(partner)
                    else:
                        messages.warning(
                            request,
                            "Your partner could not be added. Check the registration number, "
                            "or the partner may already be in another project.",
                        )
                messages.success(request, "Your FYP proposal has been submitted.")
        return redirect('fyp')

    milestones = []
    done_count = 0
    progress = 0
    if project:
        milestones = list(project.fypmilestone_set.all())
        done_count = sum(1 for m in milestones if m.completed)
        progress = round(done_count * 100 / len(milestones)) if milestones else 0

    return render(request, 'fyp.html', {
        'student': student,
        'project': project,
        'members': project.members.all() if project else [],
        'milestones': milestones,
        'done_count': done_count,
        'progress': progress,
        'today': timezone.localdate(),
    })

def _plo_key(code):
    m = re.search(r'\d+', code or '')
    return (int(m.group()) if m else 999, code or '')


def _band(percent):
    if percent is None:
        return '-'
    if percent >= 75:
        return 'High'
    if percent >= 50:
        return 'Medium'
    return 'Low'


@login_required
def obe(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', 'clo')
    context = {'student': student, 'tab': tab}

    if student:
        enrollments = list(Enrollment.objects.filter(student=student, active=True)
                           .select_related('course'))
        score_map = {(s.enrollment_id, s.clo_id): s
                     for s in CLOScore.objects.filter(enrollment__in=enrollments)}

        course_data = []
        plo_totals = {}
        achieved = total = 0
        for e in enrollments:
            clo_rows = []
            plo_pcts = {}
            for clo in CLO.objects.filter(course=e.course).order_by('code'):
                s = score_map.get((e.id, clo.id))
                pct = None
                if s and s.total_marks:
                    pct = round(float(s.marks_obtained) * 100 / float(s.total_marks), 1)
                clo_rows.append({'clo': clo, 'percent': pct,
                                 'achieved': None if pct is None else pct >= 50})
                if pct is not None:
                    total += 1
                    achieved += 1 if pct >= 50 else 0
                    if clo.plo:
                        plo_pcts.setdefault(clo.plo, []).append(pct)
                        plo_totals.setdefault(clo.plo, []).append(pct)
            course_data.append({
                'course': e.course, 'clos': clo_rows,
                'plo_avg': {p: round(sum(v) / len(v), 1) for p, v in plo_pcts.items()},
            })

        descriptions = {p.code: p.description for p in PLO.objects.all()}
        codes = sorted(set(descriptions) | set(plo_totals), key=_plo_key)

        for c in course_data:
            c['cells'] = []
            for code in codes:
                v = c['plo_avg'].get(code)
                c['cells'].append({'percent': v, 'band': _band(v)})

        summary = []
        for code in codes:
            v = plo_totals.get(code)
            avg = round(sum(v) / len(v), 1) if v else None
            summary.append({'code': code, 'description': descriptions.get(code, ''),
                            'percent': avg, 'band': _band(avg)})

        context.update({
            'courses': course_data, 'codes': codes, 'summary': summary,
            'clo_achieved': achieved, 'clo_total': total,
        })
    return render(request, 'obe.html', context)

def clear_otp_session(request):
    for key in OTP_SESSION_KEYS:
        request.session.pop(key, None)


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST.get('username', '').strip(),
            password=request.POST.get('password', ''),
        )
        if user is None:
            error = "Invalid username or password."
        else:
            code = f"{secrets.randbelow(1000000):06d}"
            request.session['otp_user_id'] = user.id
            request.session['otp_code'] = code
            request.session['otp_expires'] = time.time() + OTP_VALID_SECONDS
            request.session['otp_attempts'] = 0

            if user.email:
                send_mail(
                    'Your UniSphere verification code',
                    f"Your one-time code is {code}. It is valid for 5 minutes.",
                    None,
                    [user.email],
                    fail_silently=True,
                )
            if settings.OTP_SHOW_ON_SCREEN:
                messages.info(request, f"Demo mode: your verification code is {code}")
            return redirect('verify_otp')

    return render(request, 'login.html', {'error': error})


def verify_otp(request):
    user_id = request.session.get('otp_user_id')
    if not user_id:
        return redirect('login')

    if request.method == 'POST':
        attempts = request.session.get('otp_attempts', 0) + 1
        request.session['otp_attempts'] = attempts

        if time.time() > request.session.get('otp_expires', 0):
            clear_otp_session(request)
            messages.error(request, "The code has expired. Please log in again.")
            return redirect('login')
        if attempts > OTP_MAX_ATTEMPTS:
            clear_otp_session(request)
            messages.error(request, "Too many wrong attempts. Please log in again.")
            return redirect('login')

        entered = request.POST.get('otp', '').strip()
        if entered == request.session.get('otp_code'):
            user = get_object_or_404(User, id=user_id)
            clear_otp_session(request)
            login(request, user)
            return redirect('dashboard')
        messages.error(request, "Incorrect code. Please try again.")

    return render(request, 'verify_otp.html')


def _rating(value):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if 1 <= v <= 5 else None


@login_required
def survey(request):
    student = Student.objects.filter(user=request.user).first()
    tab = request.GET.get('tab', '')
    today = timezone.localdate()

    if request.method == 'POST' and student:
        action = request.POST.get('action')

        if action == 'teaching':
            tab = 'teaching'
            enrollment = Enrollment.objects.filter(
                id=request.POST.get('enrollment_id'), student=student).first()
            scores = [_rating(request.POST.get(k)) for k in ('content', 'delivery', 'punctuality', 'support')]
            if not enrollment:
                messages.error(request, 'Course not found.')
            elif None in scores:
                messages.error(request, 'Please rate every item.')
            elif TeachingEvaluation.objects.filter(enrollment=enrollment).exists():
                messages.error(request, 'You have already evaluated this course.')
            else:
                TeachingEvaluation.objects.create(
                    enrollment=enrollment, content=scores[0], delivery=scores[1],
                    punctuality=scores[2], support=scores[3],
                    comments=request.POST.get('comments', '').strip())
                messages.success(request, 'Thank you. Your evaluation has been submitted.')

        elif action == 'survey':
            tab = 'general'
            sv = Survey.objects.filter(id=request.POST.get('survey_id'), active=True,
                                       deadline__gte=today).first()
            if not sv:
                messages.error(request, 'This survey is not available.')
            elif SurveyResponse.objects.filter(survey=sv, student=student).exists():
                messages.error(request, 'You have already completed this survey.')
            else:
                questions = list(sv.questions.all())
                ratings = {q: _rating(request.POST.get(f'q{q.id}')) for q in questions}
                if not questions or None in ratings.values():
                    messages.error(request, 'Please answer every question.')
                else:
                    resp = SurveyResponse.objects.create(
                        survey=sv, student=student,
                        comments=request.POST.get('comments', '').strip())
                    SurveyAnswer.objects.bulk_create(
                        [SurveyAnswer(response=resp, question=q, rating=r) for q, r in ratings.items()])
                    messages.success(request, 'Thank you. Your response has been submitted.')

        return redirect(f"{reverse('survey')}?tab={tab}")

    context = {
        'student': student, 'tab': tab,
        'criteria': [
            ('content', 'The course content is well organised'),
            ('delivery', 'The teacher explains concepts clearly'),
            ('punctuality', 'The teacher is punctual and regular'),
            ('support', 'The teacher is helpful and approachable'),
        ],
    }
    if student:
        enrollments = list(Enrollment.objects.filter(student=student).select_related('course'))
        evals = {e.enrollment_id: e for e in TeachingEvaluation.objects.filter(enrollment__in=enrollments)}
        teachers = {}
        for s in ClassSession.objects.filter(course_id__in=[e.course_id for e in enrollments]):
            if s.teacher:
                teachers.setdefault(s.course_id, s.teacher)
        responded = set(SurveyResponse.objects.filter(student=student).values_list('survey_id', flat=True))
        context['teaching_rows'] = [
            {'enrollment': e, 'evaluation': evals.get(e.id), 'teacher': teachers.get(e.course_id)}
            for e in enrollments]
        context['survey_rows'] = [
            {'survey': s, 'done': s.id in responded, 'open': s.deadline >= today,
             'questions': list(s.questions.all())}
            for s in Survey.objects.filter(active=True)]
    return render(request, 'survey.html', context)

@login_required
def campus_map(request):
    return render(request, 'campus_map.html',
                  {'plans': CampusMapImage.objects.all()})