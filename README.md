# 🎓 AI-Powered Adaptive Quiz Generator

A full-stack intelligent quiz generation system that creates personalized assessments based on your learning materials and adapts to your performance.

## 🌟 Features

- **📄 PDF Document Analysis**: Upload lecture materials and automatically extract key topics
- **🎯 Baseline Assessment**: Generate comprehensive quizzes covering all identified topics
- **📊 Performance Analysis**: Detailed topic-by-topic breakdown of student performance
- **🔄 Adaptive Learning**: Personalized quiz generation based on performance level:
  - **Advanced** (75%+): Challenging application-based questions
  - **Average** (50-75%): Balanced review and challenge questions
  - **Remedial** (<50%): Foundational concept reinforcement
- **📥 Export to ODT**: Download personalized quizzes in OpenDocument format

## 🏗️ Architecture

### Backend (Flask + LangGraph)
- **Flask API**: RESTful API server for handling requests
- **LangGraph**: Workflow orchestration for quiz generation pipeline
- **OpenRouter AI**: Flexible LLM access for content generation
- **State Management**: Persistent job tracking with checkpoints

### Frontend (Streamlit)
- **Interactive UI**: User-friendly interface for the complete workflow
- **Real-time Updates**: Live progress tracking and result display
- **Responsive Design**: Clean, modern interface with visual feedback

## 📁 Project Structure

```
ai-quiz-generator/
├── backend/
│   ├── app.py              # Flask API server
│   ├── workflow.py         # LangGraph state, nodes, and graph logic
│   ├── utils.py            # Helper functions (PDF parsing, ODT creation)
│   ├── prompts.py          # LLM system prompts
│   ├── requirements.txt    # Python dependencies
│   └── .env.example        # Environment variable template
│
└── frontend/
    ├── app.py              # Streamlit application
    └── requirements.txt    # Python dependencies
```

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- OpenRouter API key (get one at [openrouter.ai](https://openrouter.ai))

### Installation

1. **Clone or download the project**:
```bash
cd ai-quiz-generator
```

2. **Set up the Backend**:
```bash
cd backend
pip install -r requirements.txt
```

3. **Configure environment variables**:
```bash
cp .env.example .env
# Edit .env and add your OpenRouter API key
```

4. **Set up the Frontend** (in a new terminal):
```bash
cd frontend
pip install -r requirements.txt
```

### Running the Application

1. **Start the Backend** (Terminal 1):
```bash
cd backend
python app.py
```
The Flask API will start on `http://127.0.0.1:5000`

2. **Start the Frontend** (Terminal 2):
```bash
cd frontend
streamlit run app.py
```
The Streamlit app will open in your browser at `http://localhost:8501`

## 📖 How to Use

### Step 1: Upload Document
- Click "Choose a PDF file" and select your lecture material
- Click "Analyze and Generate Baseline Quiz"
- Wait for the system to analyze the content and generate questions

### Step 2: Take Baseline Quiz
- Read each question carefully
- Select your answer for all questions
- Click "Submit Answers & Get Personalized Quiz"

### Step 3: View Results
- Review your performance analysis
- See topic-by-topic breakdown
- Receive your personalized quiz based on performance level

### Step 4: Download Quiz
- Click "Download Quiz (ODT)" to save your personalized quiz
- Open with Microsoft Word, LibreOffice, or Google Docs

## 🔌 API Endpoints

### POST `/upload_document`
Upload a PDF file and receive a job ID.

**Request**: Multipart form data with `file` field
**Response**:
```json
{
  "job_id": "uuid",
  "filename": "lecture.pdf",
  "message": "File uploaded successfully"
}
```

### POST `/start_baseline_quiz`
Generate the baseline assessment quiz.

**Request**:
```json
{
  "job_id": "uuid"
}
```

**Response**:
```json
{
  "job_id": "uuid",
  "baseline_quiz": {...},
  "topics": [...]
}
```

### POST `/submit_results`
Submit student answers and get personalized quiz.

**Request**:
```json
{
  "job_id": "uuid",
  "results_json": {
    "1": "A",
    "2": "B",
    ...
  }
}
```

**Response**:
```json
{
  "job_id": "uuid",
  "student_group": "advanced",
  "analysis_report": [...],
  "personalized_quiz": {...}
}
```

### GET `/download_quiz?job_id=uuid`
Download the personalized quiz as an ODT file.

**Response**: ODT file download

## 🧠 How It Works

### LangGraph Workflow

1. **Document Ingestion**: Extract text from uploaded PDF
2. **Topic Analysis**: Use LLM to identify key topics and concepts
3. **Baseline Quiz Generation**: Create 10-question assessment covering all topics
4. **Wait for Results**: Interrupt workflow until student completes quiz
5. **Performance Analysis**: Calculate scores per topic and determine student level
6. **Personalized Quiz Generation**: Create adaptive quiz based on performance
7. **ODT Export**: Generate downloadable document with quiz content

### Adaptive Logic

- **Score < 50%**: Remedial quiz with foundational questions
- **Score 50-75%**: Balanced quiz mixing review and challenge
- **Score > 75%**: Advanced quiz with application-based questions

## 🛠️ Technical Details

### Backend Technologies
- **Flask**: Web framework for RESTful API
- **LangGraph**: Workflow orchestration and state management
- **LangChain**: LLM integration and prompt management
- **OpenRouter**: Multi-model LLM API access
- **PyPDF**: PDF text extraction
- **odfpy**: OpenDocument format generation
- **Pandas**: Data analysis for performance metrics

### Frontend Technologies
- **Streamlit**: Interactive web application framework
- **Requests**: HTTP client for API communication

## 🔒 Security Notes

- API keys are stored in `.env` file (never commit to version control)
- File uploads are limited to 16MB
- Uploaded files are stored in temporary directory
- Job states are managed in-memory (not persisted to disk)

## 🎨 Customization

### Changing the LLM Model
Edit `backend/workflow.py`:
```python
return ChatOpenAI(
    model="google/gemini-pro",  # Change to any OpenRouter model
    openai_api_base="https://openrouter.ai/api/v1",
    openai_api_key=api_key,
    temperature=0.7,
)
```

### Modifying Quiz Length
Edit `backend/prompts.py` and change the number in:
- `SYSTEM_PROMPT_BASELINE_QUIZ`: "Generate a 10-question..." → "Generate a 15-question..."
- Personalized quiz prompts: "Generate 5..." → "Generate 7..."

### Adjusting Performance Thresholds
Edit `backend/workflow.py` in the `analyze_performance` function:
```python
if overall_percentage < 50:  # Change threshold
    student_group = "remedial"
elif overall_percentage >= 75:  # Change threshold
    student_group = "advanced"
```

## 🐛 Troubleshooting

### Backend won't start
- Check that `OPENROUTER_API_KEY` is set in `.env`
- Verify all dependencies are installed: `pip install -r requirements.txt`

### Frontend can't connect to backend
- Ensure backend is running on `http://127.0.0.1:5000`
- Check firewall settings

### Quiz generation is slow
- This is normal - LLM calls can take 10-30 seconds each
- Consider using faster models like `google/gemini-flash`

## 📄 License

This project is provided as-is for educational and demonstration purposes.

## 🤝 Contributing

Feel free to fork, modify, and extend this project for your needs!

## 💡 Future Enhancements

- [ ] Database persistence for job states
- [ ] User authentication and multi-user support
- [ ] Support for more document formats (DOCX, TXT)
- [ ] Quiz history and progress tracking
- [ ] Export to multiple formats (PDF, DOCX)
- [ ] Real-time collaborative quiz taking
- [ ] Advanced analytics and learning insights

## 📞 Support

For issues or questions, please check the troubleshooting section or review the code comments for detailed implementation notes.

---

**Built with ❤️ using LangGraph, OpenRouter AI, Flask, and Streamlit**