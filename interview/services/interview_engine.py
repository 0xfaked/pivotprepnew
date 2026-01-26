"""
Interview Engine
Orchestrates the interview flow using composable blocks
"""

from typing import Dict, Any, List, Optional
from .composable_blocks import QuestionBlock, EvaluationBlock, AdaptationBlock, FeedbackBlock
import time
import random
import string


class InterviewEngine:
    """Main interview orchestration engine"""
    
    def __init__(self, interview_type: str, user_context: Dict[str, Any]):
        self.state = {
            'type': interview_type,
            'userContext': user_context,
            'qaHistory': [],
            'isComplete': False,
            'startTime': time.time(),
            'endTime': None,
            'nextDifficulty': 'easy',
            'currentQuestion': None
        }
        
        # Initialize composable blocks
        self.question_block = QuestionBlock()
        self.evaluation_block = EvaluationBlock()
        self.adaptation_block = AdaptationBlock()
        self.feedback_block = FeedbackBlock()
    
    async def generate_next_question(self) -> Dict[str, Any]:
        """Generate the next interview question"""
        
        # Use stored next difficulty, or default to 'easy' for first question
        current_difficulty = self.state.get('nextDifficulty', 'easy')
        if len(self.state['qaHistory']) == 0:
            current_difficulty = 'easy'
        
        performance_score = self._calculate_performance_score()
        
        result = await self.question_block.execute({
            'interviewType': self.state['type'],
            'userContext': self.state['userContext'],
            'questionHistory': self.state['qaHistory'],
            'currentDifficulty': current_difficulty,
            'performanceScore': performance_score
        })
        
        question = {
            'id': f"q-{int(time.time())}-{''.join(random.choices(string.ascii_lowercase + string.digits, k=9))}",
            'text': result['question'],
            'difficulty': result['difficulty'],
            'type': self.state['type'],
            'timestamp': time.time()
        }
        
        self.state['currentQuestion'] = question
        return question
    
    async def submit_answer(self, answer_text: str) -> Dict[str, Any]:
        """Submit an answer and get evaluation"""
        
        if not self.state.get('currentQuestion'):
            raise ValueError('No active question')
        
        current_question = self.state['currentQuestion']
        
        answer = {
            'questionId': current_question['id'],
            'text': answer_text,
            'timestamp': time.time()
        }
        
        # Evaluate the answer
        eval_result = await self.evaluation_block.execute({
            'interviewType': self.state['type'],
            'userContext': self.state['userContext'],
            'question': current_question['text'],
            'answer': answer_text,
            'difficulty': current_question['difficulty']
        })
        
        # Create QA item
        qa_item = {
            'question': current_question,
            'answer': answer,
            'evaluation': eval_result['evaluation'],
            'score': eval_result['score']
        }
        
        # Add to history
        self.state['qaHistory'].append(qa_item)
        
        # Determine next difficulty if not at max questions
        if len(self.state['qaHistory']) < 10:
            adapt_result = await self.adaptation_block.execute({
                'interviewType': self.state['type'],
                'userContext': self.state['userContext'],
                'questionHistory': self.state['qaHistory'],
                'score': eval_result['score'],
                'performanceScore': self._calculate_performance_score(),
                'currentDifficulty': current_question['difficulty']
            })
            
            self.state['nextDifficulty'] = adapt_result['nextDifficulty']
            self.state['currentQuestion'] = None
        
        return qa_item
    
    async def complete_interview(self) -> Dict[str, Any]:
        """Complete the interview and generate final feedback"""
        
        if len(self.state['qaHistory']) < 5:
            raise ValueError('Interview must have at least 5 Q&A turns')
        
        self.state['isComplete'] = True
        self.state['endTime'] = time.time()
        
        # Generate final feedback
        feedback_result = await self.feedback_block.execute({
            'interviewType': self.state['type'],
            'userContext': self.state['userContext'],
            'questionHistory': self.state['qaHistory']
        })
        
        self.state['overallScore'] = feedback_result['overallScore']
        
        return {
            'overallScore': feedback_result['overallScore'],
            'maxScore': feedback_result['maxScore'],
            'minScore': feedback_result['minScore'],
            'strengths': feedback_result['strengths'],
            'weaknesses': feedback_result['weaknesses'],
            'overallFeedback': feedback_result['overallFeedback'],
            'recommendation': feedback_result['recommendation']
        }
    
    def get_state(self) -> Dict[str, Any]:
        """Get current interview state"""
        return self.state.copy()
    
    def get_qa_history(self) -> List[Dict[str, Any]]:
        """Get Q&A history"""
        return self.state['qaHistory'].copy()
    
    def get_question_count(self) -> int:
        """Get number of questions answered"""
        return len(self.state['qaHistory'])
    
    def can_complete(self) -> bool:
        """Check if interview can be completed"""
        return len(self.state['qaHistory']) >= 5
    
    def is_complete(self) -> bool:
        """Check if interview is complete"""
        return self.state.get('isComplete', False)
    
    def _calculate_performance_score(self) -> float:
        """Calculate average performance score"""
        if not self.state['qaHistory']:
            return 50.0
        
        scores = [qa['score'] for qa in self.state['qaHistory']]
        return sum(scores) / len(scores)
