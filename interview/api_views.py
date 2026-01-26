"""
REST API Views for the interview system
"""

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from .models import InterviewSession, Question, Answer, Evaluation, QAPair
from .services.interview_engine import InterviewEngine
from .services.unified_ai_service import get_unified_service
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


def run_async(coro):
    """Helper to run async functions in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@api_view(['POST'])
def start_interview(request):
    """Initialize a new interview session"""
    try:
        data = request.data
        interview_type = data.get('interviewType')
        user_context = data.get('userContext', {})
        
        if not interview_type:
            return Response(
                {'error': 'Interview type is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Optimize Resume if too long
        resume = user_context.get('resume', '')
        if resume and len(resume) > 1000:
            logger.info("Resume too long, summarizing...")
            ai_service = get_unified_service()
            if ai_service.has_api_key():
                try:
                    summary_prompt = f"Summarize this resume into key skills, experience, and role history (max 300 words). Focus on details relevant to a {interview_type} interview:\n\n{resume}"
                    # Use generate_feedback as generic text-to-text
                    summary = run_async(ai_service.generate_feedback(summary_prompt))
                    user_context['resume'] = f"[AI SUMMARIZED RESUME]\n{summary}"
                    logger.info("Resume summarized successfully.")
                except Exception as e:
                    logger.warning(f"Failed to summarize resume: {e}")
        
        # Create session in database
        session = InterviewSession.objects.create(
            interview_type=interview_type,
            user_context=user_context,
            next_difficulty='easy'
        )
        
        # Store session ID in Django session
        request.session['interview_session_id'] = session.id
        
        return Response({
            'sessionId': session.id,
            'interviewType': interview_type,
            'message': 'Interview session started successfully'
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f'Error starting interview: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def next_question(request):
    """Generate and return the next interview question"""
    try:
        session_id = request.session.get('interview_session_id')
        if not session_id:
            return Response(
                {'error': 'No active interview session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session = InterviewSession.objects.get(id=session_id)
        
        # Get Q&A history
        qa_history = []
        for qa_pair in session.qa_pairs.all().order_by('created_at'):
            qa_history.append({
                'question': {
                    'id': qa_pair.question.question_id,
                    'text': qa_pair.question.text,
                    'difficulty': qa_pair.question.difficulty,
                    'type': qa_pair.question.question_type
                },
                'answer': {
                    'text': qa_pair.answer.text
                },
                'evaluation': {
                    'score': qa_pair.evaluation.score,
                    'feedback': qa_pair.evaluation.feedback,
                    'strength': qa_pair.evaluation.strength,
                    'improvement': qa_pair.evaluation.improvement
                },
                'score': qa_pair.score
            })
        
        # Create engine and generate question
        engine = InterviewEngine(session.interview_type, session.user_context)
        engine.state['qaHistory'] = qa_history
        engine.state['nextDifficulty'] = session.next_difficulty
        
        question_data = run_async(engine.generate_next_question())
        
        # Save question to database
        question = Question.objects.create(
            session=session,
            text=question_data['text'],
            difficulty=question_data['difficulty'],
            question_type=session.interview_type,
            question_id=question_data['id']
        )
        
        return Response({
            'question': {
                'id': question.question_id,
                'text': question.text,
                'difficulty': question.difficulty,
                'type': question.question_type
            },
            'questionNumber': len(qa_history) + 1
        }, status=status.HTTP_200_OK)
        
    except InterviewSession.DoesNotExist:
        return Response(
            {'error': 'Interview session not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f'Error generating question: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def submit_answer(request):
    """Submit an answer and get evaluation"""
    try:
        session_id = request.session.get('interview_session_id')
        if not session_id:
            return Response(
                {'error': 'No active interview session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        data = request.data
        question_id = data.get('questionId')
        answer_text = data.get('answer')
        
        if not question_id or not answer_text:
            return Response(
                {'error': 'Question ID and answer are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session = InterviewSession.objects.get(id=session_id)
        question = Question.objects.get(question_id=question_id, session=session)
        
        # Get Q&A history
        qa_history = []
        for qa_pair in session.qa_pairs.all().order_by('created_at'):
            qa_history.append({
                'question': {
                    'id': qa_pair.question.question_id,
                    'text': qa_pair.question.text,
                    'difficulty': qa_pair.question.difficulty,
                    'type': qa_pair.question.question_type
                },
                'answer': {
                    'text': qa_pair.answer.text
                },
                'evaluation': {
                    'score': qa_pair.evaluation.score,
                    'feedback': qa_pair.evaluation.feedback,
                    'strength': qa_pair.evaluation.strength,
                    'improvement': qa_pair.evaluation.improvement
                },
                'score': qa_pair.score
            })
        
        # Create engine and submit answer
        engine = InterviewEngine(session.interview_type, session.user_context)
        engine.state['qaHistory'] = qa_history
        engine.state['currentQuestion'] = {
            'id': question.question_id,
            'text': question.text,
            'difficulty': question.difficulty,
            'type': question.question_type
        }
        
        qa_item = run_async(engine.submit_answer(answer_text))
        
        # Save to database
        answer = Answer.objects.create(
            question=question,
            text=answer_text
        )
        
        evaluation = Evaluation.objects.create(
            answer=answer,
            score=qa_item['evaluation']['score'],
            feedback=qa_item['evaluation']['feedback'],
            strength=qa_item['evaluation']['strength'],
            improvement=qa_item['evaluation']['improvement']
        )
        
        qa_pair = QAPair.objects.create(
            session=session,
            question=question,
            answer=answer,
            evaluation=evaluation,
            score=qa_item['score']
        )
        
        # Update session's next difficulty
        session.next_difficulty = engine.state.get('nextDifficulty', 'medium')
        session.save()
        
        return Response({
            'evaluation': {
                'score': evaluation.score,
                'feedback': evaluation.feedback,
                'strength': evaluation.strength,
                'improvement': evaluation.improvement
            },
            'canComplete': engine.can_complete(),
            'questionCount': engine.get_question_count()
        }, status=status.HTTP_200_OK)
        
    except InterviewSession.DoesNotExist:
        return Response(
            {'error': 'Interview session not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Question.DoesNotExist:
        return Response(
            {'error': 'Question not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f'Error submitting answer: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def complete_interview(request):
    """Complete the interview and generate final report"""
    try:
        session_id = request.session.get('interview_session_id')
        if not session_id:
            return Response(
                {'error': 'No active interview session'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session = InterviewSession.objects.get(id=session_id)
        
        # Get Q&A history
        qa_history = []
        for qa_pair in session.qa_pairs.all().order_by('created_at'):
            qa_history.append({
                'question': {
                    'id': qa_pair.question.question_id,
                    'text': qa_pair.question.text,
                    'difficulty': qa_pair.question.difficulty,
                    'type': qa_pair.question.question_type
                },
                'answer': {
                    'text': qa_pair.answer.text
                },
                'evaluation': {
                    'score': qa_pair.evaluation.score,
                    'feedback': qa_pair.evaluation.feedback,
                    'strength': qa_pair.evaluation.strength,
                    'improvement': qa_pair.evaluation.improvement
                },
                'score': qa_pair.score
            })
        
        if len(qa_history) < 5:
            return Response(
                {'error': 'Interview must have at least 5 questions answered'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create engine and complete interview
        engine = InterviewEngine(session.interview_type, session.user_context)
        engine.state['qaHistory'] = qa_history
        
        report = run_async(engine.complete_interview())
        
        # Update session
        session.is_complete = True
        session.overall_score = report['overallScore']
        session.save()
        
        # Store report in session for results page
        request.session['feedback_report'] = report
        request.session['qa_history'] = qa_history
        
        return Response(report, status=status.HTTP_200_OK)
        
    except InterviewSession.DoesNotExist:
        return Response(
            {'error': 'Interview session not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f'Error completing interview: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
def get_help(request):
    """Get AI help/hints for the candidate"""
    try:
        data = request.data
        query = data.get('query', '')
        
        if not query:
            return Response(
                {'error': 'Query is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ai_service = get_unified_service()
        # get_general_help was in gemini_service, unified_service doesn't have it yet.
        # But wait, UnifiedService redirects to providers.
        # Providers have generate_question, evaluate_response, generate_feedback.
        # We can use generate_feedback for help too.
        prompt = f"Provide a helpful hint or explanation for: {query}. Keep it brief."
        help_response = run_async(ai_service.generate_feedback(prompt))
        
        return Response({
            'help': help_response
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f'Error getting help: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_session(request, session_id):
    """Get interview session state"""
    try:
        session = InterviewSession.objects.get(id=session_id)
        
        qa_pairs = []
        for qa_pair in session.qa_pairs.all().order_by('created_at'):
            qa_pairs.append({
                'question': {
                    'text': qa_pair.question.text,
                    'difficulty': qa_pair.question.difficulty
                },
                'answer': {
                    'text': qa_pair.answer.text
                },
                'evaluation': {
                    'score': qa_pair.evaluation.score,
                    'feedback': qa_pair.evaluation.feedback
                },
                'score': qa_pair.score
            })
        
        return Response({
            'sessionId': session.id,
            'interviewType': session.interview_type,
            'userContext': session.user_context,
            'isComplete': session.is_complete,
            'overallScore': session.overall_score,
            'qaHistory': qa_pairs
        }, status=status.HTTP_200_OK)
        
    except InterviewSession.DoesNotExist:
        return Response(
            {'error': 'Interview session not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f'Error getting session: {str(e)}')
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
