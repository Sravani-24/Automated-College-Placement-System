from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Avg, Count, Sum
from django.utils import timezone
from django.core.paginator import Paginator
from django.views.decorators.csrf import csrf_exempt
from django.forms import modelform_factory
from django import forms
import json
from datetime import datetime, timedelta

from .models import (
    Assessment, AssessmentCategory, Question, QuestionOption, 
    AssessmentAttempt, Answer, SoftSkillsQuestion, SoftSkillsResponse,
    MockInterview, CodingTestCase
)
from students.models import Student


@login_required
def assessment_dashboard(request):
    """Main dashboard for assessments"""
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    # Get recent attempts
    recent_attempts = AssessmentAttempt.objects.filter(student=student).order_by('-submitted_at')[:5]
    
    # Get available assessments
    available_assessments = Assessment.objects.filter(is_active=True).exclude(
        attempts__student=student
    ).order_by('-created_at')[:10]
    
    # Get statistics
    total_attempts = AssessmentAttempt.objects.filter(student=student).count()
    passed_attempts = AssessmentAttempt.objects.filter(student=student, is_passed=True).count()
    avg_score = AssessmentAttempt.objects.filter(student=student, percentage__isnull=False).aggregate(
        avg_score=Avg('percentage')
    )['avg_score'] or 0
    
    context = {
        'recent_attempts': recent_attempts,
        'available_assessments': available_assessments,
        'total_attempts': total_attempts,
        'passed_attempts': passed_attempts,
        'avg_score': round(avg_score, 2),
    }
    
    return render(request, 'assessments/dashboard.html', context)


@login_required
def assessment_list(request):
    """List all available assessments"""
    assessments = Assessment.objects.filter(is_active=True).order_by('-created_at')
    
    # Filtering
    category_filter = request.GET.get('category', '').strip()
    difficulty_filter = request.GET.get('difficulty', '').strip()
    type_filter = request.GET.get('type', '').strip()
    search_query = request.GET.get('search', '').strip()
    
    if category_filter and category_filter != 'None':
        assessments = assessments.filter(category__name__icontains=category_filter)
    
    if difficulty_filter and difficulty_filter != 'None':
        assessments = assessments.filter(difficulty=difficulty_filter)
    
    if type_filter and type_filter != 'None':
        assessments = assessments.filter(assessment_type=type_filter)
    
    if search_query and search_query != 'None' and search_query != '':
        assessments = assessments.filter(
            Q(title__icontains=search_query) | 
            Q(description__icontains=search_query)
        )
    
    # Get filter options
    categories = AssessmentCategory.objects.filter(is_active=True).order_by('name')
    
    # Pagination
    paginator = Paginator(assessments, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'assessments': page_obj,
        'categories': categories,
        'current_filters': {
            'category': category_filter,
            'difficulty': difficulty_filter,
            'type': type_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'assessments/assessment_list.html', context)


@login_required
def start_assessment(request, assessment_id):
    """Start an assessment"""
    assessment = get_object_or_404(Assessment, id=assessment_id, is_active=True)
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    # Check if student has already attempted this assessment
    existing_attempt = AssessmentAttempt.objects.filter(
        student=student, 
        assessment=assessment
    ).first()
    
    if existing_attempt:
        if existing_attempt.submitted_at:
            messages.info(request, "You have already completed this assessment.")
            return redirect('assessments:assessment_result', attempt_id=existing_attempt.id)
        else:
            # Resume existing attempt
            return redirect('assessments:take_assessment', attempt_id=existing_attempt.id)
    
    # Check max attempts
    attempt_count = AssessmentAttempt.objects.filter(student=student, assessment=assessment).count()
    if attempt_count >= assessment.max_attempts:
        messages.error(request, f"You have reached the maximum number of attempts ({assessment.max_attempts}) for this assessment.")
        return redirect('assessments:assessment_list')
    
    # Create new attempt
    attempt = AssessmentAttempt.objects.create(
        student=student,
        assessment=assessment
    )
    
    return redirect('assessments:take_assessment', attempt_id=attempt.id)


@login_required
def take_assessment(request, attempt_id):
    """Take an assessment"""
    attempt = get_object_or_404(AssessmentAttempt, id=attempt_id, student__user=request.user)
    
    if attempt.submitted_at:
        messages.info(request, "This assessment has already been submitted.")
        return redirect('assessments:assessment_result', attempt_id=attempt.id)
    
    # Get questions
    questions = attempt.assessment.questions.filter(is_active=True).order_by('order')
    
    # Calculate time remaining
    time_elapsed = timezone.now() - attempt.started_at
    time_remaining = attempt.assessment.duration_minutes - int(time_elapsed.total_seconds() / 60)
    
    if time_remaining <= 0:
        # Auto-submit if time is up
        return redirect('assessments:submit_assessment', attempt_id=attempt.id)
    
    context = {
        'attempt': attempt,
        'questions': questions,
        'time_remaining': time_remaining,
    }
    
    return render(request, 'assessments/take_assessment.html', context)


@login_required
def submit_answer(request, attempt_id):
    """Submit an answer to a question"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    attempt = get_object_or_404(AssessmentAttempt, id=attempt_id, student__user=request.user)
    
    if attempt.submitted_at:
        return JsonResponse({'error': 'Assessment already submitted'}, status=400)
    
    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')
        answer_text = data.get('answer_text', '')
        selected_options = data.get('selected_options', [])
        
        question = get_object_or_404(Question, id=question_id, assessment=attempt.assessment)
        
        # Get or create answer
        answer, created = Answer.objects.get_or_create(
            attempt=attempt,
            question=question,
            defaults={'answer_text': answer_text}
        )
        
        if not created:
            answer.answer_text = answer_text
            answer.selected_options.clear()
        
        # Handle different question types
        if question.question_type == 'multiple_choice':
            for option_id in selected_options:
                option = QuestionOption.objects.get(id=option_id, question=question)
                answer.selected_options.add(option)
            
            # Check if answer is correct
            correct_options = question.options.filter(is_correct=True)
            selected_correct = answer.selected_options.filter(is_correct=True)
            answer.is_correct = (correct_options.count() == selected_correct.count() and 
                               correct_options.count() == answer.selected_options.count())
            answer.points_earned = question.points if answer.is_correct else 0
            
        elif question.question_type == 'true_false':
            # For true/false, answer_text should be 'True' or 'False'
            correct_answer = question.options.filter(is_correct=True).first()
            if correct_answer and correct_answer.option_text.lower() == answer_text.lower():
                answer.is_correct = True
                answer.points_earned = question.points
            else:
                answer.is_correct = False
                answer.points_earned = 0
                
        elif question.question_type == 'coding':
            # For coding questions, we'll evaluate later
            answer.points_earned = 0  # Will be updated after evaluation
        
        answer.save()
        
        return JsonResponse({'success': True, 'points': answer.points_earned})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
def submit_assessment(request, attempt_id):
    """Submit the entire assessment"""
    attempt = get_object_or_404(AssessmentAttempt, id=attempt_id, student__user=request.user)
    
    if attempt.submitted_at:
        messages.info(request, "Assessment already submitted.")
        return redirect('assessments:assessment_result', attempt_id=attempt.id)
    
    # Calculate score
    total_points = attempt.assessment.questions.filter(is_active=True).aggregate(
        total=Sum('points')
    )['total'] or 0
    
    earned_points = attempt.answers.aggregate(
        earned=Sum('points_earned')
    )['earned'] or 0
    
    percentage = (earned_points / total_points * 100) if total_points > 0 else 0
    is_passed = percentage >= attempt.assessment.passing_score
    
    # Calculate time taken
    time_taken = timezone.now() - attempt.started_at
    time_taken_minutes = int(time_taken.total_seconds() / 60)
    
    # Update attempt
    attempt.submitted_at = timezone.now()
    attempt.score = earned_points
    attempt.percentage = percentage
    attempt.is_passed = is_passed
    attempt.time_taken_minutes = time_taken_minutes
    attempt.save()
    
    messages.success(request, f"Assessment submitted! Your score: {percentage:.1f}%")
    return redirect('assessments:assessment_result', attempt_id=attempt.id)


@login_required
def assessment_result(request, attempt_id):
    """View assessment results"""
    attempt = get_object_or_404(AssessmentAttempt, id=attempt_id, student__user=request.user)
    
    if not attempt.submitted_at:
        messages.error(request, "Assessment not yet submitted.")
        return redirect('assessments:take_assessment', attempt_id=attempt.id)
    
    # Get answers with questions
    answers = attempt.answers.select_related('question').prefetch_related('selected_options')
    
    context = {
        'attempt': attempt,
        'answers': answers,
    }
    
    return render(request, 'assessments/assessment_result.html', context)


@login_required
def soft_skills_assessment(request):
    """Soft skills assessment"""
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    # Check if already completed
    if SoftSkillsResponse.objects.filter(student=student).exists():
        messages.info(request, "You have already completed the soft skills assessment.")
        return redirect('assessments:soft_skills_result')
    
    questions = SoftSkillsQuestion.objects.filter(is_active=True).order_by('category', 'id')
    
    if request.method == 'POST':
        # Process responses
        for question in questions:
            rating = request.POST.get(f'question_{question.id}')
            response_text = request.POST.get(f'response_{question.id}', '')
            
            if rating:
                SoftSkillsResponse.objects.create(
                    student=student,
                    question=question,
                    rating=int(rating),
                    response_text=response_text
                )
        
        messages.success(request, "Soft skills assessment completed successfully!")
        return redirect('assessments:soft_skills_result')
    
    context = {
        'questions': questions,
    }
    
    return render(request, 'assessments/soft_skills_assessment.html', context)


@login_required
def soft_skills_result(request):
    """Soft skills assessment results"""
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    responses = SoftSkillsResponse.objects.filter(student=student).select_related('question')
    
    # Calculate category-wise scores
    category_scores = {}
    for response in responses:
        category = response.question.category
        if category not in category_scores:
            category_scores[category] = {'total': 0, 'count': 0}
        category_scores[category]['total'] += response.rating
        category_scores[category]['count'] += 1
    
    # Calculate averages
    for category in category_scores:
        category_scores[category]['average'] = (
            category_scores[category]['total'] / category_scores[category]['count']
        )
    
    context = {
        'responses': responses,
        'category_scores': category_scores,
    }
    
    return render(request, 'assessments/soft_skills_result.html', context)


@login_required
def mock_interview_list(request):
    """List mock interviews"""
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    interviews = MockInterview.objects.filter(student=student).order_by('-scheduled_at')
    
    context = {
        'interviews': interviews,
    }
    
    return render(request, 'assessments/mock_interview_list.html', context)


@login_required
def request_mock_interview(request):
    """Request a mock interview"""
    student = getattr(request.user, 'student_profile', None)
    
    if not student:
        messages.error(request, "Student profile not found.")
        return redirect('accounts:auth_options')
    
    if request.method == 'POST':
        # Process interview request
        scheduled_at = request.POST.get('scheduled_at')
        duration = request.POST.get('duration', 60)
        
        if scheduled_at:
            try:
                scheduled_datetime = datetime.fromisoformat(scheduled_at.replace('Z', '+00:00'))
                
                MockInterview.objects.create(
                    student=student,
                    interviewer=None,  # Will be assigned by admin
                    scheduled_at=scheduled_datetime,
                    duration_minutes=int(duration)
                )
                
                messages.success(request, "Mock interview request submitted successfully!")
                return redirect('assessments:mock_interview_list')
                
            except ValueError:
                messages.error(request, "Invalid date format.")
    
    context = {}
    return render(request, 'assessments/request_mock_interview.html', context)

