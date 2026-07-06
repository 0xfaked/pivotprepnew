# Django AI Interview System

A powerful AI-powered interview practice platform built with Django and Google's Gemini AI. Practice HR, Technical, and Behavioral interviews with adaptive questioning and real-time feedback.

## Features

- 🤖 **Adaptive AI Questioning**: Questions adjust difficulty based on your performance
- 📊 **Real-Time Feedback**: Instant scoring and detailed evaluation on every answer
- 🎯 **Personalized Questions**: Tailored to your role, skills, and resume
- 📈 **Comprehensive Reports**: Detailed analysis with strengths and weaknesses
- 💡 **AI Help System**: Get hints and clarification when needed
- 🎨 **Modern UI**: Beautiful glassmorphism design with smooth animations
- 🔄 **Multiple Interview Types**: HR, Technical, and Behavioral interviews

## Tech Stack

- **Backend**: Django 6.0.1
- **AI**: Google Gemini API
- **Database**: SQLite (development) / PostgreSQL (production-ready)
- **Frontend**: Django Templates + Modern CSS
- **API**: Django REST Framework

## Installation

### Prerequisites

- Python 3.10+
- pip
- Virtual environment (recommended)

### Setup

1. **Clone or navigate to the project:**
   ```bash
   cd /Users/paraseknathsuroshi/Desktop/new_interview/django_interview
   ```

2. **Create and activate virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   
   Create a `.env` file in the project root:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   DEBUG=True
   SECRET_KEY=your-secret-key-here
   ```

   Get a free Gemini API key at: https://makersuite.google.com/app/apikey

5. **Run migrations:**
   ```bash
   python manage.py migrate
   ```

6. **Start the development server:**
   ```bash
   python manage.py runserver
   ```

7. **Access the application:**
   
   Open your browser to: http://127.0.0.1:8000/

## Usage

### Starting an Interview

1. Navigate to the landing page
2. Click "Start Your Interview Practice"
3. Select interview type (HR, Technical, or Behavioral)
4. Fill in your details:
   - Target role (e.g., "Senior Software Engineer")
   - Experience level
   - Key skills (comma-separated)
   - Resume/background (optional but recommended for personalized questions)
5. Click "Start Interview"

### During the Interview

1. Read each question carefully
2. Type your answer in the text area
3. Click "Send" to submit
4. Review instant feedback with score
5. Continue with the next question
6. Use the "Help" button if you need hints
7. After answering at least 5 questions, click "Complete Interview"

### Viewing Results

- Overall score (0-100)
- Highest and lowest scores
- Comprehensive feedback
- Personalized recommendations
- Strengths (top 3 best answers)
- Areas for improvement (top 3 weakest answers)
- Question-by-question review

## Project Structure

```
django_interview/
├── django_interview/          # Project configuration
│   ├── settings.py           # Django settings
│   └── urls.py               # Root URL routing
├── interview/                # Main application
│   ├── models.py            # Database models
│   ├── views.py             # Template views
│   ├── api_views.py         # REST API endpoints
│   ├── urls.py              # App URL routing
│   ├── services/            # Business logic
│   │   ├── gemini_service.py       # Gemini AI integration
│   │   ├── composable_blocks.py    # AI blocks system
│   │   └── interview_engine.py     # Interview orchestration
│   ├── templates/           # HTML templates
│   │   └── interview/
│   │       ├── base.html
│   │       ├── landing.html
│   │       ├── setup.html
│   │       ├── interview.html
│   │       └── results.html
│   └── static/              # CSS, JavaScript
│       └── css/
│           └── style.css
├── .env                     # Environment variables
├── requirements.txt         # Python dependencies
└── manage.py               # Django management script
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/interview/start/` | POST | Initialize interview session |
| `/api/interview/next-question/` | POST | Get next question |
| `/api/interview/submit-answer/` | POST | Submit answer and get evaluation |
| `/api/interview/complete/` | POST | Complete interview and get report |
| `/api/interview/help/` | POST | Get AI help/hints |
| `/api/interview/session/<id>/` | GET | Get session state |

## Configuration

### Environment Variables

- `GEMINI_API_KEY`: Your Google Gemini API key (required)
- `DEBUG`: Set to `True` for development, `False` for production
- `SECRET_KEY`: Django secret key for security

### Interview Settings

- **Minimum Questions**: 5
- **Maximum Questions**: 10
- **Difficulty Levels**: Easy, Medium, Hard
- **Interview Types**: HR, Technical, Behavioral

## Development

### Running Tests

```bash
python manage.py test
```

### Creating Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Admin Panel

Create a superuser to access the Django admin:

```bash
python manage.py createsuperuser
```

Access admin at: http://127.0.0.1:8000/admin/

## Production Deployment

### Recommended Steps

1. **Update settings:**
   - Set `DEBUG = False`
   - Configure `ALLOWED_HOSTS`
   - Use strong `SECRET_KEY`

2. **Database:**
   - Switch to PostgreSQL
   - Configure database credentials

3. **Static Files:**
   - Run `python manage.py collectstatic`
   - Configure AWS S3 or CDN

4. **WSGI Server:**
   - Use Gunicorn or uWSGI
   - Configure Nginx as reverse proxy

5. **Security:**
   - Enable HTTPS
   - Configure CORS properly
   - Set up security headers

## Troubleshooting

### Common Issues

**Issue**: "No module named 'google.generativeai'"
- **Solution**: Run `pip install google-generativeai`

**Issue**: "API key not set"
- **Solution**: Check your `.env` file and ensure `GEMINI_API_KEY` is set

**Issue**: "Database errors"
- **Solution**: Run `python manage.py migrate`

**Issue**: "Static files not loading"
- **Solution**: Run `python manage.py collectstatic` and check `STATICFILES_DIRS` in settings

## Contributing

This is a demonstration project. For production use, consider:

- Adding user authentication
- Implementing interview history tracking
- Adding export functionality (PDF reports)
- Integrating video recording
- Adding analytics dashboard
- Implementing caching (Redis)
- Adding automated tests
- Setting up CI/CD pipeline

## License

This project is for educational and demonstration purposes.

## Credits

- **AI**: Google Gemini API
- **Framework**: Django
- **Design**: Modern glassmorphism with custom CSS
- **Fonts**: Inter (Google Fonts)

## Support

For issues or questions:
1. Check the walkthrough documentation
2. Review the implementation plan
3. Examine the code comments
4. Test with the development server

---

**Built with ❤️ using Django and Gemini AI**
THIS ARE THE MY FIRST CHANGE TO A CLONED REPOSITORY HAHAHAHAHA

