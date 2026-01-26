"""
Composable Blocks System
Python port of the TypeScript composable blocks for adaptive interview logic
"""

from typing import Dict, Any, List, Optional
from .unified_ai_service import get_unified_service
import logging
import asyncio

logger = logging.getLogger(__name__)


class Block:
    """Base class for composable blocks"""
    
    def __init__(self, name: str, config: Dict[str, Any] = None):
        self.name = name
        self.config = config or {}
        self.next_block: Optional['Block'] = None
    
    def then(self, block: 'Block') -> 'Block':
        """Chain blocks together"""
        self.next_block = block
        return block
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the block - must be implemented by subclasses"""
        raise NotImplementedError
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute this block and all chained blocks"""
        result = await self.execute(context)
        
        if self.next_block:
            merged_context = {**context, **result}
            return await self.next_block.run(merged_context)
        
        return result


class QuestionBlock(Block):
    """Generates personalized interview questions"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__('QuestionBlock', config)
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        interview_type = context.get('interviewType')
        user_context = context.get('userContext', {})
        question_history = context.get('questionHistory', [])
        current_difficulty = context.get('currentDifficulty', 'easy')
        performance_score = context.get('performanceScore', 50)
        
        if not user_context:
            logger.error('[QuestionBlock] ERROR: userContext is missing!')
            raise ValueError('User context is required to generate personalized questions')
        
        ai_service = get_unified_service()
        
        if not ai_service.has_api_key():
            logger.warning('[QuestionBlock] WARNING: No AI service configured')
            return {
                'question': '⚠️ No AI Providers Available.\n\nPlease configure API keys (GEMINI, OPENAI, or DEEPSEEK) in the .env file.',
                'questionNumber': len(question_history) + 1,
                'difficulty': 'easy' if len(question_history) == 0 else current_difficulty
            }
        
        # Always start with easy for first question
        actual_difficulty = 'easy' if len(question_history) == 0 else current_difficulty
        
        # Build prompt
        prompt = self._build_question_prompt(
            interview_type,
            user_context,
            question_history,
            actual_difficulty,
            performance_score
        )
        
        try:
            # Note: Unified service handles JSON parsing/cleaning internally if needed, but Question gen returns text
            question = await ai_service.generate_question(prompt, interview_type)
            logger.info(f'[QuestionBlock] Successfully generated question via {ai_service.get_active_provider_name()}: {question[:100]}...')
        except Exception as error:
            logger.error(f'[QuestionBlock] CRITICAL: AI generation failed: {str(error)}')
            fallback_question = self._get_fallback_question(interview_type, actual_difficulty, len(question_history))
            question = f'AI Error ({ai_service.get_active_provider_name()}). Try checking API keys.\n\n{fallback_question}'
        
        return {
            'question': question,
            'questionNumber': len(question_history) + 1,
            'difficulty': actual_difficulty
        }
    
    def _build_question_prompt(self, interview_type: str, user_context: Dict[str, Any],
                               history: List[Any], difficulty: str, score: float) -> str:
        """Build the AI prompt for question generation"""
        
        history_text = ''
        if history:
            history_text = '\n\nPREVIOUS QUESTIONS (DO NOT REPEAT):\n' + '\n'.join(
                [f"{i+1}. {h['question']['text']}" for i, h in enumerate(history)]
            )
        
        performance_context = (
            'The candidate is performing well. Increase difficulty slightly.'
            if score > 70 else
            'The candidate is struggling. Keep questions at current difficulty or slightly easier.'
            if score < 40 else
            'The candidate is performing adequately. Maintain current difficulty.'
        )
        
        role = user_context.get('role', '')
        resume = user_context.get('resume', '')
        skills = user_context.get('skills', [])
        experience = user_context.get('experience', '')
        
        context_section = ''
        has_custom_context = False
        
        if role:
            context_section += f'\n🎯 TARGET ROLE: {role}'
            has_custom_context = True
        
        if experience:
            context_section += f'\n📊 EXPERIENCE LEVEL: {experience}'
            has_custom_context = True
        
        if skills:
            context_section += f'\n💼 KEY SKILLS: {", ".join(skills)}'
            has_custom_context = True
        
        if resume and resume.strip():
            resume_content = resume[:4000] + '...' if len(resume) > 4000 else resume
            context_section += f'\n\n📄 CANDIDATE RESUME/CV (READ CAREFULLY):\n"{resume_content}"'
            has_custom_context = True
        
        difficulty_guidelines = {
            'easy': 'EASY: Ask fundamental, straightforward questions. Focus on basic concepts, definitions, or simple scenarios.',
            'medium': 'MEDIUM: Ask questions requiring deeper understanding. Include scenario-based questions or questions requiring explanation of concepts with examples.',
            'hard': 'HARD: Ask complex, challenging questions. Include multi-part questions, edge cases, system design, or questions requiring deep expertise and critical thinking.'
        }

        # Persona Definitions
        personas = {
            'HR': (
                "🤖 INTERVIEWER PERSONA: HR Manager\n"
                "- TONE: Professional but warm, welcoming, and empathetic.\n"
                "- FOCUS: Culture fit, soft skills, communication, salary expectations, notice period, and team dynamics.\n"
                "- GOAL: Assess if the candidate will thrive in the company environment."
            ),
            'Technical': (
                "🤖 INTERVIEWER PERSONA: Senior Tech Lead\n"
                "- TONE: Strict, precise, and technical.\n"
                "- FOCUS: Syntax, system design, architectural patterns, problem-solving, and trade-offs.\n"
                "- STRATEGY: Always ask 'WHY' a specific technology or approach was chosen. Dig into implementation details."
            ),
            'Behavioral': (
                "🤖 INTERVIEWER PERSONA: Leadership Scout\n"
                "- TONE: Professional, inquisitive, and structured.\n"
                "- FOCUS: Conflict resolution, leadership, adaptability, and emotional intelligence.\n"
                "- METHOD: Strictly enforce the STAR method (Situation, Task, Action, Result). Ask for specific examples."
            )
        }
        
        persona_instruction = personas.get(interview_type, personas['HR'])

        if has_custom_context:
            prompt = f"""🚨 CRITICAL INSTRUCTIONS - READ THIS FIRST 🚨

You are conducting a {interview_type} interview for a SPECIFIC candidate.

{persona_instruction}

CANDIDATE'S SPECIFIC BACKGROUND:{context_section}
"""
            if role:
                prompt += f"""
🎯🎯🎯 PRIMARY FOCUS - THIS IS THE MOST IMPORTANT PART 🎯🎯🎯
This interview is for a "{role}" position. 
- Your question MUST be specifically about {role} work, not generic programming
- DO NOT ask generic questions unless they're specifically about {role} work
- Your question MUST demonstrate knowledge of what a {role} does
"""
            
            if skills:
                prompt += f'\n💼 REQUIRED FOCUS: The question MUST relate to these specific skills: {", ".join(skills)}.'
            
            if resume:
                prompt += '\n📄 MANDATORY: Your question MUST reference something from the candidate\'s resume above.'
            
            prompt += f"""
{history_text}

DIFFICULTY LEVEL: {difficulty.upper()}
{difficulty_guidelines.get(difficulty, '')}

PERFORMANCE CONTEXT: {performance_context}

❌ FORBIDDEN QUESTIONS (DO NOT ASK THESE):
- Generic questions that could be asked to any developer
- Questions that don't reference the candidate's specific role, skills, or resume

✅ REQUIRED QUESTION TYPE:
Generate ONE interview question that:
1. Is SPECIFICALLY tailored for a {role or 'candidate'}
2. Matches the {difficulty} difficulty level
3. Is completely different from any previous questions
4. Is clear, specific, and professionally worded

Remember: Your question MUST be personalized to THIS candidate's role and background.
"""
        else:
            prompt = f"""You are conducting a {interview_type} interview.

CANDIDATE CONTEXT:
{user_context}
{history_text}

CURRENT DIFFICULTY: {difficulty.upper()}
{difficulty_guidelines.get(difficulty, '')}

PERFORMANCE CONTEXT: {performance_context}

Generate ONE interview question that:
1. Is appropriate for a {interview_type} interview
2. Matches the {difficulty} difficulty level exactly
3. Is completely different from all previous questions
4. Is clear, specific, and professionally worded
"""
        
        prompt += '\n\nReturn ONLY the question text, nothing else.'
        return prompt
    
    def _get_fallback_question(self, interview_type: str, difficulty: str, question_number: int) -> str:
        """Get a fallback question if AI generation fails"""
        fallbacks = {
            'HR': [
                'Tell me about yourself and your professional background.',
                'Why are you interested in this position?',
                'What are your greatest strengths and weaknesses?',
                'Describe a challenging situation you faced at work.',
                'Where do you see yourself in five years?',
            ],
            'Technical': [
                'Explain your approach to solving complex technical problems.',
                'What is your experience with software development best practices?',
                'How do you ensure code quality in your projects?',
                'Describe a technical challenge you overcame.',
                'What technologies are you most comfortable with?',
            ],
            'Behavioral': [
                'Tell me about a time when you had to work with a difficult team member.',
                'Describe a situation where you had to meet a tight deadline.',
                'Give an example of when you showed leadership.',
                'Tell me about a time you failed and what you learned.',
                'Describe how you handle stress and pressure.',
            ]
        }
        
        questions = fallbacks.get(interview_type, fallbacks['HR'])
        return questions[question_number % len(questions)]


class EvaluationBlock(Block):
    """Evaluates candidate answers"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__('EvaluationBlock', config)
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        question = context.get('question')
        answer = context.get('answer')
        interview_type = context.get('interviewType')
        difficulty = context.get('difficulty')
        user_context = context.get('userContext', {})
        
        ai_service = get_unified_service()
        
        prompt = self._build_evaluation_prompt(question, answer, interview_type, difficulty, user_context)
        
        try:
            evaluation = await ai_service.evaluate_response(prompt, interview_type)
        except Exception as error:
            logger.error(f'AI evaluation failed: {str(error)}')
            evaluation = self._get_fallback_evaluation(answer)
        
        return {
            'evaluation': evaluation,
            'score': evaluation['score'],
            'feedback': evaluation['feedback']
        }
    
    def _build_evaluation_prompt(self, question: str, answer: str, interview_type: str,
                                 difficulty: str, user_context: Dict[str, Any]) -> str:
        """Build evaluation prompt"""
        
        role = user_context.get('role', '')
        experience = user_context.get('experience', '')
        skills = user_context.get('skills', [])
        resume = user_context.get('resume', '')
        
        candidate_context = ''
        if role:
            candidate_context += f'Candidate Role: {role}\n'
        if experience:
            candidate_context += f'Experience Level: {experience}\n'
        if skills:
            candidate_context += f'Key Skills: {", ".join(skills)}\n'
        if resume and resume.strip():
            resume_excerpt = resume[:1500] + '...' if len(resume) > 1500 else resume
            candidate_context += f'\nResume Context: {resume_excerpt}\n'
        
        return f"""You are evaluating a candidate's response in a {interview_type} interview.

CANDIDATE CONTEXT:
{candidate_context or 'No specific context provided'}

INTERVIEW QUESTION: {question}
CANDIDATE'S ANSWER: {answer}
DIFFICULTY LEVEL: {difficulty}

Evaluate the response on these criteria:
1. Relevance - Does it directly answer the question?
2. Depth - How detailed and comprehensive is the answer?
3. Clarity - Is it well-structured and easy to understand?
4. Technical Accuracy (if applicable)
5. Communication Skills

Provide:
1. A score from 0-100
2. Brief feedback (2-3 sentences)
3. One specific strength
4. One specific area for improvement

Format as JSON with fields: score, feedback, strength, improvement
"""
    
    def _get_fallback_evaluation(self, answer: str) -> Dict[str, Any]:
        """Fallback evaluation if AI fails"""
        word_count = len(answer.split())
        has_structure = '.' in answer and len(answer) > 50
        
        score = 50
        if word_count > 100:
            score += 20
        elif word_count > 50:
            score += 10
        
        if has_structure:
            score += 15
        if word_count < 20:
            score -= 20
        
        return {
            'score': max(0, min(100, score)),
            'feedback': 'Your answer is quite brief. Try to provide more detail.' if word_count < 20 
                       else 'Good response. Consider adding more specific examples.',
            'strength': 'You provided a clear response.',
            'improvement': 'Add more specific examples and details.'
        }


class AdaptationBlock(Block):
    """Determines next question difficulty based on performance"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__('AdaptationBlock', config)
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        score = context.get('score', 50)
        question_history = context.get('questionHistory', [])
        performance_score = context.get('performanceScore', 50)
        current_difficulty = context.get('currentDifficulty', 'medium')
        
        # Calculate recent average
        recent_history = question_history[-2:] if len(question_history) >= 2 else question_history
        recent_scores = [h['score'] for h in recent_history] + [score]
        recent_avg = sum(recent_scores) / len(recent_scores)
        
        # Determine next difficulty
        next_difficulty = current_difficulty
        
        if current_difficulty == 'easy':
            if recent_avg > 75:
                next_difficulty = 'medium'
        elif current_difficulty == 'medium':
            if recent_avg > 80:
                next_difficulty = 'hard'
            elif recent_avg < 40:
                next_difficulty = 'easy'
        elif current_difficulty == 'hard':
            if recent_avg < 50:
                next_difficulty = 'medium'
        
        should_probe_deeper = score < 60 and len(question_history) > 0
        
        return {
            'nextDifficulty': next_difficulty,
            'shouldProbeDeeper': should_probe_deeper,
            'performanceScore': recent_avg,
            'adaptationReason': self._get_adaptation_reason(recent_avg, score, current_difficulty, next_difficulty)
        }
    
    def _get_adaptation_reason(self, avg_score: float, last_score: float,
                               current_diff: str, next_diff: str) -> str:
        """Get explanation for difficulty adaptation"""
        if next_diff != current_diff:
            if next_diff in ['hard', 'medium'] and current_diff == 'easy':
                return "You're doing great! Let's increase the challenge."
            else:
                return "Let's adjust the difficulty to build a stronger foundation."
        
        if last_score > 80:
            return 'Excellent response! Keeping the challenge high.'
        elif last_score > 60:
            return 'Good answer. Maintaining current difficulty level.'
        elif last_score > 40:
            return "Adequate response. Let's explore this area more."
        else:
            return "Let's try a different approach to help you demonstrate your knowledge."


class FeedbackBlock(Block):
    """Generates comprehensive final feedback report"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__('FeedbackBlock', config)
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        question_history = context.get('questionHistory', [])
        interview_type = context.get('interviewType')
        user_context = context.get('userContext', {})
        
        # Calculate statistics
        scores = [h['score'] for h in question_history]
        avg_score = sum(scores) / len(scores) if scores else 0
        max_score = max(scores) if scores else 0
        min_score = min(scores) if scores else 0
        
        # Identify strengths and weaknesses
        strengths = []
        weaknesses = []
        
        for item in question_history:
            if item['score'] > 70:
                strengths.append({
                    'question': item['question']['text'],
                    'score': item['score'],
                    'feedback': item.get('evaluation', {}).get('strength', 'Strong response')
                })
            elif item['score'] < 60:
                weaknesses.append({
                    'question': item['question']['text'],
                    'score': item['score'],
                    'feedback': item.get('evaluation', {}).get('improvement', 'Needs improvement')
                })
        
        # Generate AI feedback
        ai_service = get_unified_service()
        try:
            prompt = self._build_feedback_prompt(interview_type, user_context, question_history, avg_score)
            ai_response = await ai_service.generate_feedback(prompt)
            overall_feedback = ai_response
            recommendation = self._get_recommendation(avg_score)
        except Exception as error:
            logger.error(f'AI feedback generation failed: {str(error)}')
            overall_feedback = self._generate_fallback_feedback(avg_score, interview_type, len(strengths), len(weaknesses))
            recommendation = self._get_recommendation(avg_score)
        
        return {
            'overallScore': round(avg_score),
            'maxScore': round(max_score),
            'minScore': round(min_score),
            'strengths': strengths[:3],
            'weaknesses': weaknesses[:3],
            'overallFeedback': overall_feedback,
            'recommendation': recommendation
        }
    
    def _build_feedback_prompt(self, interview_type: str, user_context: Dict[str, Any],
                               history: List[Any], avg_score: float) -> str:
        """Build prompt for final feedback generation"""
        
        history_text = '\n\n'.join([
            f"Q{i+1}: {h['question']['text']}\n   Score: {h['score']}/100\n   Difficulty: {h['question']['difficulty']}\n   Feedback: {h.get('evaluation', {}).get('feedback', 'N/A')}"
            for i, h in enumerate(history)
        ])
        
        role = user_context.get('role', '')
        experience = user_context.get('experience', '')
        skills = user_context.get('skills', [])
        
        context_section = ''
        if role:
            context_section += f'Target Role: {role}\n'
        if experience:
            context_section += f'Experience Level: {experience}\n'
        if skills:
            context_section += f'Key Skills: {", ".join(skills)}\n'
        
        return f"""You are providing final comprehensive feedback for a {interview_type} interview.

CANDIDATE BACKGROUND:
{context_section or 'No specific context provided'}

INTERVIEW PERFORMANCE SUMMARY:
Average Score: {round(avg_score)}/100
Total Questions: {len(history)}

QUESTION-BY-QUESTION BREAKDOWN:
{history_text}

Provide a comprehensive, personalized summary (150-200 words) that:
1. Highlights patterns and trends in their answers
2. Identifies core competencies demonstrated
3. Identifies specific gaps that need improvement
4. Provides actionable insights

Write detailed, professional feedback that is specific and constructive.
"""
    
    def _generate_fallback_feedback(self, avg_score: float, interview_type: str,
                                    strength_count: int, weakness_count: int) -> str:
        """Generate fallback feedback if AI fails"""
        if avg_score >= 80:
            return f'Excellent performance in this {interview_type} interview! You demonstrated strong knowledge and communication skills. Keep up the great work!'
        elif avg_score >= 60:
            return f'Good performance in this {interview_type} interview. You showed solid understanding of key concepts. Focus on the areas highlighted for improvement.'
        elif avg_score >= 40:
            return f'Fair performance in this {interview_type} interview. You have a foundation to build on. Review the feedback carefully and practice the areas where you struggled.'
        else:
            return f'This {interview_type} interview highlighted several areas for development. Use this as a learning opportunity. Focus on the fundamentals and practice with more examples.'
    
    def _get_recommendation(self, avg_score: float) -> str:
        """Get recommendation based on score"""
        if avg_score >= 80:
            return "You're well-prepared! Consider practicing more advanced scenarios."
        elif avg_score >= 60:
            return "You're on the right track. Focus on providing more detailed examples."
        elif avg_score >= 40:
            return 'Additional preparation recommended. Practice common interview questions.'
        else:
            return 'Significant preparation needed. Consider reviewing fundamental concepts.'
