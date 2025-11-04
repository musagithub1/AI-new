"""
LangGraph workflow for adaptive quiz generation
"""

import os
import json
from typing import TypedDict, List, Dict, Annotated
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from prompts import (
    SYSTEM_PROMPT_ANALYZER,
    SYSTEM_PROMPT_BASELINE_QUIZ,
    SYSTEM_PROMPT_REMEDIAL_QUIZ,
    SYSTEM_PROMPT_ADVANCED_QUIZ,
    SYSTEM_PROMPT_AVERAGE_QUIZ
)
from utils import parse_pdf, create_odt_file, calculate_topic_scores


# Define the state
class QuizGraphState(TypedDict):
    job_id: str
    file_path: str
    document_text: str
    extracted_topics: List[str]
    baseline_quiz_json: Dict
    student_results: Dict
    analysis_report: List[Dict]
    student_group: str  # "remedial", "average", "advanced"
    personalized_quiz_json: Dict
    odt_file_path: str
    error: str


# Initialize OpenRouter client
def get_llm():
    """Initialize and return the OpenRouter LLM client"""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found in environment variables")
    
    return ChatOpenAI(
        model="x-ai/grok-code-fast-1",
        openai_api_base="https://openrouter.ai/api/v1",
        openai_api_key=api_key,
        temperature=0.7,
    )


# Node functions
def ingest_document(state: QuizGraphState) -> QuizGraphState:
    """Extract text from the uploaded document"""
    try:
        print(f"[ingest_document] Processing file: {state['file_path']}")
        document_text = parse_pdf(state["file_path"])
        print(f"[ingest_document] Extracted {len(document_text)} characters")
        return {**state, "document_text": document_text}
    except Exception as e:
        print(f"[ingest_document] Error: {str(e)}")
        return {**state, "error": f"Document ingestion error: {str(e)}"}


def analyze_topics(state: QuizGraphState) -> QuizGraphState:
    """Analyze document and extract key topics"""
    try:
        print("[analyze_topics] Analyzing document for topics...")
        llm = get_llm()
        
        messages = [
            SystemMessage(content=SYSTEM_PROMPT_ANALYZER),
            HumanMessage(content=f"Document text:\n\n{state['document_text'][:4000]}")  # Limit text
        ]
        
        response = llm.invoke(messages)
        
        # Parse JSON response
        topics_text = response.content.strip()
        if topics_text.startswith("```json"):
            topics_text = topics_text.split("```json")[1].split("```")[0].strip()
        elif topics_text.startswith("```"):
            topics_text = topics_text.split("```")[1].split("```")[0].strip()
        
        extracted_topics = json.loads(topics_text)
        print(f"[analyze_topics] Extracted {len(extracted_topics)} topics")
        
        return {**state, "extracted_topics": extracted_topics}
    except Exception as e:
        print(f"[analyze_topics] Error: {str(e)}")
        return {**state, "error": f"Topic analysis error: {str(e)}"}


def generate_baseline_quiz(state: QuizGraphState) -> QuizGraphState:
    """Generate the initial baseline assessment quiz"""
    try:
        print("[generate_baseline_quiz] Generating baseline quiz...")
        llm = get_llm()
        
        topics_str = "\n".join([f"- {topic}" for topic in state["extracted_topics"]])
        
        messages = [
            SystemMessage(content=SYSTEM_PROMPT_BASELINE_QUIZ),
            HumanMessage(content=f"Topics to cover:\n{topics_str}")
        ]
        
        response = llm.invoke(messages)
        
        # Parse JSON response
        quiz_text = response.content.strip()
        if quiz_text.startswith("```json"):
            quiz_text = quiz_text.split("```json")[1].split("```")[0].strip()
        elif quiz_text.startswith("```"):
            quiz_text = quiz_text.split("```")[1].split("```")[0].strip()
        
        baseline_quiz = json.loads(quiz_text)
        print(f"[generate_baseline_quiz] Generated quiz with {len(baseline_quiz.get('questions', []))} questions")
        
        return {**state, "baseline_quiz_json": baseline_quiz}
    except Exception as e:
        print(f"[generate_baseline_quiz] Error: {str(e)}")
        return {**state, "error": f"Baseline quiz generation error: {str(e)}"}


def wait_for_results(state: QuizGraphState) -> QuizGraphState:
    """Interrupt point - wait for student to complete the quiz"""
    print("[wait_for_results] Waiting for student results...")
    # This is an interrupt node - the graph will pause here
    return state


def analyze_performance(state: QuizGraphState) -> QuizGraphState:
    """Analyze student performance and determine student group"""
    try:
        print("[analyze_performance] Analyzing student performance...")
        
        # Calculate topic-level scores
        analysis_report = calculate_topic_scores(
            state["baseline_quiz_json"],
            state["student_results"]
        )
        
        # Calculate overall score
        total_questions = len(state["baseline_quiz_json"]["questions"])
        correct_answers = sum(1 for q in state["baseline_quiz_json"]["questions"]
                            if state["student_results"].get(str(q["id"])) == q["correct_answer"])
        overall_percentage = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        print(f"[analyze_performance] Overall score: {overall_percentage:.1f}%")
        
        # Determine student group
        if overall_percentage < 50:
            student_group = "remedial"
        elif overall_percentage >= 75:
            student_group = "advanced"
        else:
            student_group = "average"
        
        print(f"[analyze_performance] Student group: {student_group}")
        
        return {
            **state,
            "analysis_report": analysis_report,
            "student_group": student_group
        }
    except Exception as e:
        print(f"[analyze_performance] Error: {str(e)}")
        return {**state, "error": f"Performance analysis error: {str(e)}"}


def generate_personalized_quiz(state: QuizGraphState) -> QuizGraphState:
    """Generate personalized quiz based on student performance"""
    try:
        print(f"[generate_personalized_quiz] Generating {state['student_group']} quiz...")
        llm = get_llm()
        
        # Identify weak and strong topics
        weak_topics = [item["topic"] for item in state["analysis_report"] if item["percentage"] < 60]
        strong_topics = [item["topic"] for item in state["analysis_report"] if item["percentage"] >= 75]
        
        # Select appropriate prompt based on student group
        if state["student_group"] == "remedial":
            prompt = SYSTEM_PROMPT_REMEDIAL_QUIZ.format(
                weak_topics=", ".join(weak_topics) if weak_topics else "all topics"
            )
        elif state["student_group"] == "advanced":
            prompt = SYSTEM_PROMPT_ADVANCED_QUIZ.format(
                strong_topics=", ".join(strong_topics) if strong_topics else "all topics"
            )
        else:  # average
            prompt = SYSTEM_PROMPT_AVERAGE_QUIZ.format(
                weak_topics=", ".join(weak_topics) if weak_topics else "none",
                strong_topics=", ".join(strong_topics) if strong_topics else "none"
            )
        
        messages = [
            SystemMessage(content=prompt),
            HumanMessage(content=f"Performance analysis:\n{json.dumps(state['analysis_report'], indent=2)}")
        ]
        
        response = llm.invoke(messages)
        
        # Parse JSON response
        quiz_text = response.content.strip()
        if quiz_text.startswith("```json"):
            quiz_text = quiz_text.split("```json")[1].split("```")[0].strip()
        elif quiz_text.startswith("```"):
            quiz_text = quiz_text.split("```")[1].split("```")[0].strip()
        
        personalized_quiz = json.loads(quiz_text)
        print(f"[generate_personalized_quiz] Generated personalized quiz")
        
        return {**state, "personalized_quiz_json": personalized_quiz}
    except Exception as e:
        print(f"[generate_personalized_quiz] Error: {str(e)}")
        return {**state, "error": f"Personalized quiz generation error: {str(e)}"}


def save_quiz_to_odt(state: QuizGraphState) -> QuizGraphState:
    """Save the personalized quiz to an ODT file"""
    try:
        print("[save_quiz_to_odt] Creating ODT file...")
        
        odt_path = create_odt_file(
            state["personalized_quiz_json"],
            state["job_id"]
        )
        
        print(f"[save_quiz_to_odt] ODT file created: {odt_path}")
        
        return {**state, "odt_file_path": odt_path}
    except Exception as e:
        print(f"[save_quiz_to_odt] Error: {str(e)}")
        return {**state, "error": f"ODT creation error: {str(e)}"}


# Build the graph
def create_quiz_graph():
    """Create and compile the LangGraph workflow"""
    
    workflow = StateGraph(QuizGraphState)
    
    # Add nodes
    workflow.add_node("ingest_document", ingest_document)
    workflow.add_node("analyze_topics", analyze_topics)
    workflow.add_node("generate_baseline_quiz", generate_baseline_quiz)
    workflow.add_node("wait_for_results", wait_for_results)
    workflow.add_node("analyze_performance", analyze_performance)
    workflow.add_node("generate_personalized_quiz", generate_personalized_quiz)
    workflow.add_node("save_quiz_to_odt", save_quiz_to_odt)
    
    # Define edges
    workflow.set_entry_point("ingest_document")
    workflow.add_edge("ingest_document", "analyze_topics")
    workflow.add_edge("analyze_topics", "generate_baseline_quiz")
    workflow.add_edge("generate_baseline_quiz", "wait_for_results")
    workflow.add_edge("wait_for_results", "analyze_performance")
    workflow.add_edge("analyze_performance", "generate_personalized_quiz")
    workflow.add_edge("generate_personalized_quiz", "save_quiz_to_odt")
    workflow.add_edge("save_quiz_to_odt", END)
    
    # Compile with checkpointer for state persistence
    checkpointer = MemorySaver()
    app = workflow.compile(checkpointer=checkpointer, interrupt_before=["wait_for_results"])
    
    return app


# Create the compiled graph
quiz_app = create_quiz_graph()