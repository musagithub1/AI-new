"""
Streamlit Frontend for AI Adaptive Quiz Generator
"""

import streamlit as st
import requests
import json
from io import BytesIO

# Configuration
FLASK_API_URL = "http://127.0.0.1:5000"

# Initialize session state
if 'job_id' not in st.session_state:
    st.session_state.job_id = None
if 'baseline_quiz' not in st.session_state:
    st.session_state.baseline_quiz = None
if 'topics' not in st.session_state:
    st.session_state.topics = None
if 'student_answers' not in st.session_state:
    st.session_state.student_answers = {}
if 'personalized_quiz' not in st.session_state:
    st.session_state.personalized_quiz = None
if 'analysis' not in st.session_state:
    st.session_state.analysis = None


def reset_session():
    """Reset all session state variables"""
    st.session_state.job_id = None
    st.session_state.baseline_quiz = None
    st.session_state.topics = None
    st.session_state.student_answers = {}
    st.session_state.personalized_quiz = None
    st.session_state.analysis = None


# Page configuration
st.set_page_config(
    page_title="AI Adaptive Quiz Generator",
    page_icon="🎓",
    layout="wide"
)

# Header
st.title("🎓 AI-Powered Adaptive Quiz Generator")
st.markdown("""
This intelligent system generates personalized quizzes based on your learning materials and adapts to your performance.
Upload a PDF lecture document to get started!
""")

# Sidebar with instructions
with st.sidebar:
    st.header("📖 How It Works")
    st.markdown("""
    1. **Upload** your lecture PDF
    2. **Take** the baseline assessment quiz
    3. **Receive** a personalized quiz based on your performance
    4. **Download** your quiz as an ODT file
    """)
    
    st.divider()
    
    st.header("🎯 Performance Levels")
    st.markdown("""
    - **Advanced** (75%+): Challenging application questions
    - **Average** (50-75%): Balanced review and challenge
    - **Remedial** (<50%): Foundational concept reinforcement
    """)
    
    st.divider()
    
    if st.button("🔄 Start Over", use_container_width=True):
        reset_session()
        st.rerun()

# Main content area
st.divider()

# Step 1: Upload Document
st.header("📤 Step 1: Upload Your Lecture Material")

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=['pdf'],
    help="Upload a lecture PDF to generate a quiz"
)

if uploaded_file is not None and st.session_state.job_id is None:
    if st.button("🚀 Analyze and Generate Baseline Quiz", type="primary", use_container_width=True):
        with st.spinner("🔄 Uploading document and analyzing content..."):
            try:
                # Upload the file
                files = {'file': (uploaded_file.name, uploaded_file, 'application/pdf')}
                upload_response = requests.post(f"{FLASK_API_URL}/upload_document", files=files)
                
                if upload_response.status_code == 200:
                    upload_data = upload_response.json()
                    st.session_state.job_id = upload_data['job_id']
                    
                    st.success(f"✅ Document uploaded successfully! Job ID: {st.session_state.job_id}")
                    
                    # Generate baseline quiz
                    with st.spinner("🎯 Generating baseline assessment quiz..."):
                        quiz_response = requests.post(
                            f"{FLASK_API_URL}/start_baseline_quiz",
                            json={"job_id": st.session_state.job_id}
                        )
                        
                        if quiz_response.status_code == 200:
                            quiz_data = quiz_response.json()
                            st.session_state.baseline_quiz = quiz_data['baseline_quiz']
                            st.session_state.topics = quiz_data['topics']
                            st.success("✅ Baseline quiz generated successfully!")
                            st.rerun()
                        else:
                            st.error(f"❌ Error generating quiz: {quiz_response.json().get('error', 'Unknown error')}")
                else:
                    st.error(f"❌ Upload failed: {upload_response.json().get('error', 'Unknown error')}")
                    
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# Step 2: Take Baseline Quiz
if st.session_state.baseline_quiz is not None and st.session_state.personalized_quiz is None:
    st.divider()
    st.header("📝 Step 2: Complete the Baseline Assessment")
    
    # Display topics
    with st.expander("📚 Topics Covered in This Quiz", expanded=False):
        for i, topic in enumerate(st.session_state.topics, 1):
            st.markdown(f"{i}. {topic}")
    
    st.info("⏱️ Take your time and answer all questions to the best of your ability.")
    
    # Create the quiz form
    with st.form("baseline_quiz_form"):
        quiz = st.session_state.baseline_quiz
        
        st.subheader(quiz.get('quiz_title', 'Baseline Quiz'))
        
        # Display each question
        for question in quiz.get('questions', []):
            q_id = str(question['id'])
            
            st.markdown(f"---")
            st.markdown(f"**Question {question['id']}** - *Topic: {question['topic']}*")
            st.markdown(f"{question['question']}")
            
            # Create radio button for options
            options = question['options']
            option_labels = [f"{key}. {value}" for key, value in options.items()]
            
            selected = st.radio(
                f"Select your answer for Question {question['id']}:",
                options=list(options.keys()),
                format_func=lambda x: f"{x}. {options[x]}",
                key=f"q_{q_id}",
                label_visibility="collapsed"
            )
            
            st.session_state.student_answers[q_id] = selected
        
        st.markdown("---")
        
        # Submit button
        submitted = st.form_submit_button("✅ Submit Answers & Get Personalized Quiz", type="primary", use_container_width=True)
        
        if submitted:
            # Check if all questions are answered
            total_questions = len(quiz.get('questions', []))
            if len(st.session_state.student_answers) < total_questions:
                st.error("⚠️ Please answer all questions before submitting!")
            else:
                with st.spinner("🔬 Analyzing your performance and generating personalized quiz..."):
                    try:
                        # Submit results to backend
                        results_response = requests.post(
                            f"{FLASK_API_URL}/submit_results",
                            json={
                                "job_id": st.session_state.job_id,
                                "results_json": st.session_state.student_answers
                            }
                        )
                        
                        if results_response.status_code == 200:
                            results_data = results_response.json()
                            st.session_state.personalized_quiz = results_data.get('personalized_quiz', {})
                            st.session_state.analysis = {
                                'student_group': results_data.get('student_group', ''),
                                'analysis_report': results_data.get('analysis_report', []),
                                'odt_file_path': results_data.get('odt_file_path', '')
                            }
                            st.success("✅ Analysis complete! Your personalized quiz is ready!")
                            st.rerun()
                        else:
                            st.error(f"❌ Error: {results_response.json().get('error', 'Unknown error')}")
                            
                    except Exception as e:
                        st.error(f"❌ Error submitting results: {str(e)}")

# Step 3: Display Results and Personalized Quiz
if st.session_state.personalized_quiz is not None:
    st.divider()
    st.header("📊 Step 3: Your Performance Analysis")
    
    analysis = st.session_state.analysis
    
    # Display student group with color coding
    group = analysis['student_group']
    if group == 'advanced':
        st.success(f"### 🌟 Performance Level: **{group.upper()}**")
        st.balloons()
    elif group == 'average':
        st.info(f"### 📈 Performance Level: **{group.upper()}**")
    else:
        st.warning(f"### 💪 Performance Level: **{group.upper()}**")
    
    # Display topic-by-topic analysis
    st.subheader("📋 Topic-by-Topic Breakdown")
    
    report = analysis['analysis_report']
    
    # Create a nice display of the analysis
    cols = st.columns(3)
    for i, topic_data in enumerate(report):
        col_idx = i % 3
        with cols[col_idx]:
            percentage = topic_data['percentage']
            
            # Color code based on performance
            if percentage >= 75:
                color = "🟢"
            elif percentage >= 50:
                color = "🟡"
            else:
                color = "🔴"
            
            st.metric(
                label=f"{color} {topic_data['topic'][:30]}...",
                value=f"{percentage}%",
                delta=f"{topic_data['correct']}/{topic_data['total']} correct"
            )
    
    # Detailed table
    with st.expander("📊 View Detailed Analysis Table"):
        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )
    
    st.divider()
    
    # Display personalized quiz
    st.header("🎯 Your Personalized Quiz")
    
    p_quiz = st.session_state.personalized_quiz
    
    st.subheader(p_quiz.get('quiz_title', 'Personalized Quiz'))
    
    if 'message' in p_quiz:
        st.info(p_quiz['message'])
    
    # Display questions
    for question in p_quiz.get('questions', []):
        with st.expander(f"📌 Question {question['id']}: {question['topic']}", expanded=True):
            st.markdown(f"**{question['question']}**")
            
            st.markdown("**Options:**")
            for key, value in question['options'].items():
                st.markdown(f"- **{key}.** {value}")
            
            st.markdown(f"**✅ Correct Answer:** {question['correct_answer']}")
            
            if 'explanation' in question:
                st.markdown(f"**💡 Explanation:** {question['explanation']}")
    
    st.divider()
    
    # Download button
    st.header("📥 Download Your Quiz")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        Download your personalized quiz as an **ODT file** (OpenDocument Text format).
        You can open this file with:
        - Microsoft Word
        - LibreOffice Writer
        - Google Docs
        """)
    
    with col2:
        if st.button("📥 Download Quiz (ODT)", type="primary", use_container_width=True):
            try:
                # Download the file
                download_response = requests.get(
                    f"{FLASK_API_URL}/download_quiz",
                    params={"job_id": st.session_state.job_id}
                )
                
                if download_response.status_code == 200:
                    # Create download button
                    st.download_button(
                        label="💾 Save File",
                        data=download_response.content,
                        file_name=f"personalized_quiz_{st.session_state.job_id}.odt",
                        mime="application/vnd.oasis.opendocument.text",
                        use_container_width=True
                    )
                    st.success("✅ File ready for download!")
                else:
                    st.error("❌ Error downloading file")
                    
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: gray; padding: 20px;'>
    <p>🤖 Powered by LangGraph + OpenRouter AI | Built with Streamlit & Flask</p>
</div>
""", unsafe_allow_html=True)