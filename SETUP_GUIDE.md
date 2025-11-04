# 🚀 Quick Setup Guide

## Prerequisites Checklist

- ✅ Python 3.8+ installed
- ✅ pip package manager available
- ✅ OpenRouter API key (get from https://openrouter.ai)

## Step-by-Step Setup

### 1. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
```

Expected packages:
- flask
- flask-cors
- python-dotenv
- langgraph
- langchain-openai
- langchain-core
- pandas
- pypdf
- odfpy
- requests

### 2. Configure Environment

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your favorite editor
nano .env  # or vim, code, etc.
```

Add your OpenRouter API key:
```
OPENROUTER_API_KEY="sk-or-v1-your-actual-api-key-here"
```

**Getting an API Key:**
1. Go to https://openrouter.ai
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy and paste into .env file

### 3. Install Frontend Dependencies

```bash
cd ../frontend
pip install -r requirements.txt
```

Expected packages:
- streamlit
- requests

### 4. Test Backend

```bash
cd ../backend
python app.py
```

You should see:
```
Starting Flask API server...
Upload folder: /tmp/quiz_uploads
 * Running on http://127.0.0.1:5000
```

**Test the API:**
```bash
# In another terminal
curl http://127.0.0.1:5000/health
```

Expected response:
```json
{"status":"healthy","service":"AI Quiz Generator API"}
```

### 5. Test Frontend

```bash
# In another terminal
cd frontend
streamlit run app.py
```

Your browser should automatically open to `http://localhost:8501`

## Common Installation Issues

### Issue: `ModuleNotFoundError: No module named 'flask'`
**Solution**: Run `pip install -r requirements.txt` in the correct directory

### Issue: `OPENROUTER_API_KEY not set in environment`
**Solution**: Create `.env` file in backend directory with your API key

### Issue: Port 5000 already in use
**Solution**: 
```python
# In backend/app.py, change the last line to:
app.run(debug=True, host='0.0.0.0', port=5001)

# Then update frontend/app.py:
FLASK_API_URL = "http://127.0.0.1:5001"
```

### Issue: Permission denied when creating /tmp/quiz_uploads
**Solution**: 
```bash
# Create the directory manually
sudo mkdir -p /tmp/quiz_uploads
sudo chmod 777 /tmp/quiz_uploads
```

## Running Both Services

### Option 1: Two Terminal Windows

**Terminal 1 (Backend):**
```bash
cd ai-quiz-generator/backend
python app.py
```

**Terminal 2 (Frontend):**
```bash
cd ai-quiz-generator/frontend
streamlit run app.py
```

### Option 2: Using tmux (Linux/Mac)

```bash
# Start tmux
tmux

# Split window horizontally
Ctrl+B then "

# In top pane
cd ai-quiz-generator/backend
python app.py

# Switch to bottom pane (Ctrl+B then arrow down)
cd ai-quiz-generator/frontend
streamlit run app.py

# Switch between panes: Ctrl+B then arrow keys
# Detach from tmux: Ctrl+B then D
```

### Option 3: Using screen (Linux/Mac)

```bash
# Start backend in screen
screen -S backend
cd ai-quiz-generator/backend
python app.py
# Detach: Ctrl+A then D

# Start frontend in screen
screen -S frontend
cd ai-quiz-generator/frontend
streamlit run app.py
# Detach: Ctrl+A then D

# List sessions: screen -ls
# Reattach: screen -r backend (or frontend)
```

## Verification Checklist

- [ ] Backend starts without errors
- [ ] `/health` endpoint returns success
- [ ] Frontend opens in browser
- [ ] Can see upload interface
- [ ] No console errors in either terminal

## Next Steps

Once everything is running:

1. **Upload a test PDF** to verify document processing
2. **Generate a baseline quiz** to test LLM integration
3. **Submit answers** to test the complete workflow
4. **Download ODT file** to verify export functionality

## Development Tips

### Hot Reload

- **Streamlit**: Automatically reloads when you save files
- **Flask**: Running with `debug=True` enables auto-reload

### Logging

Both services print detailed logs to console. Watch for:
- `[node_name]` prefixed messages in backend
- API request/response logs
- Error tracebacks

### Testing Changes

1. Make code changes
2. Save file
3. Streamlit auto-reloads (or refresh page)
4. Flask auto-reloads (if debug=True)

## Production Deployment Notes

**⚠️ This setup is for development only!**

For production:
1. Use a production WSGI server (gunicorn, uWSGI)
2. Use a reverse proxy (nginx, Apache)
3. Enable HTTPS
4. Use proper database for state management
5. Implement user authentication
6. Set up proper logging and monitoring
7. Use environment-specific configuration

## Getting Help

If you encounter issues:

1. Check the console logs for error messages
2. Review the troubleshooting section in README.md
3. Verify all environment variables are set correctly
4. Ensure all dependencies are installed
5. Check that ports 5000 and 8501 are available

---

**Ready to go? Start with Terminal 1 and 2 above! 🚀**