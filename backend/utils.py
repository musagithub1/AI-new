"""
Utility functions for document parsing and ODT creation
"""

import os
import json
from pypdf import PdfReader
from odf.opendocument import OpenDocumentText
from odf.style import Style, TextProperties, ParagraphProperties
from odf.text import P, H, Span


def parse_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Extracted text as a string
    """
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text.strip()
    except Exception as e:
        raise Exception(f"Error parsing PDF: {str(e)}")


def create_odt_file(quiz_json: dict, job_id: str, output_dir: str = "/tmp") -> str:
    """
    Create an ODT file from quiz JSON data.
    
    Args:
        quiz_json: Quiz data in JSON format
        job_id: Unique job identifier
        output_dir: Directory to save the file
        
    Returns:
        Path to the created ODT file
    """
    try:
        # Create ODT document
        doc = OpenDocumentText()
        
        # Define styles
        # Title style
        title_style = Style(name="Title", family="paragraph")
        title_style.addElement(ParagraphProperties(textalign="center"))
        title_style.addElement(TextProperties(fontsize="18pt", fontweight="bold"))
        doc.styles.addElement(title_style)
        
        # Heading style
        heading_style = Style(name="Heading", family="paragraph")
        heading_style.addElement(TextProperties(fontsize="14pt", fontweight="bold"))
        doc.styles.addElement(heading_style)
        
        # Question style
        question_style = Style(name="Question", family="paragraph")
        question_style.addElement(TextProperties(fontsize="12pt", fontweight="bold"))
        doc.styles.addElement(question_style)
        
        # Normal text style
        normal_style = Style(name="Normal", family="paragraph")
        normal_style.addElement(TextProperties(fontsize="11pt"))
        doc.styles.addElement(normal_style)
        
        # Option style
        option_style = Style(name="Option", family="paragraph")
        option_style.addElement(ParagraphProperties(marginleft="0.5in"))
        option_style.addElement(TextProperties(fontsize="11pt"))
        doc.styles.addElement(option_style)
        
        # Answer style (for correct answers)
        answer_style = Style(name="Answer", family="paragraph")
        answer_style.addElement(ParagraphProperties(marginleft="0.5in"))
        answer_style.addElement(TextProperties(fontsize="11pt", fontweight="bold", color="#008000"))
        doc.styles.addElement(answer_style)
        
        # Add title
        title = H(outlinelevel=1, stylename=title_style, text=quiz_json.get("quiz_title", "Quiz"))
        doc.text.addElement(title)
        
        # Add message if present
        if "message" in quiz_json:
            message_p = P(stylename=normal_style, text=quiz_json["message"])
            doc.text.addElement(message_p)
            doc.text.addElement(P(stylename=normal_style, text=""))  # Empty line
        
        # Add questions
        for q in quiz_json.get("questions", []):
            # Add spacing
            doc.text.addElement(P(stylename=normal_style, text=""))
            
            # Add question number and topic
            topic_text = f"Question {q['id']} - Topic: {q['topic']}"
            topic_p = P(stylename=heading_style, text=topic_text)
            doc.text.addElement(topic_p)
            
            # Add question text
            question_p = P(stylename=question_style, text=q["question"])
            doc.text.addElement(question_p)
            
            # Add options
            for option_key, option_text in q["options"].items():
                option_full = f"{option_key}. {option_text}"
                option_p = P(stylename=option_style, text=option_full)
                doc.text.addElement(option_p)
            
            # Add spacing before answer
            doc.text.addElement(P(stylename=normal_style, text=""))
            
            # Add correct answer
            answer_text = f"Correct Answer: {q['correct_answer']}"
            answer_p = P(stylename=answer_style, text=answer_text)
            doc.text.addElement(answer_p)
            
            # Add explanation
            if "explanation" in q:
                explanation_text = f"Explanation: {q['explanation']}"
                explanation_p = P(stylename=normal_style, text=explanation_text)
                doc.text.addElement(explanation_p)
        
        # Save the document
        filename = f"quiz_{job_id}.odt"
        file_path = os.path.join(output_dir, filename)
        doc.save(file_path)
        
        return file_path
        
    except Exception as e:
        raise Exception(f"Error creating ODT file: {str(e)}")


def calculate_topic_scores(quiz_json: dict, student_results: dict) -> dict:
    """
    Calculate performance scores per topic.
    
    Args:
        quiz_json: The baseline quiz JSON
        student_results: Dictionary mapping question_id to student's answer
        
    Returns:
        Dictionary with topic-level analysis
    """
    topic_stats = {}
    
    for question in quiz_json.get("questions", []):
        q_id = str(question["id"])
        topic = question["topic"]
        correct_answer = question["correct_answer"]
        student_answer = student_results.get(q_id, "")
        
        if topic not in topic_stats:
            topic_stats[topic] = {
                "total": 0,
                "correct": 0,
                "questions": []
            }
        
        topic_stats[topic]["total"] += 1
        is_correct = (student_answer == correct_answer)
        
        if is_correct:
            topic_stats[topic]["correct"] += 1
        
        topic_stats[topic]["questions"].append({
            "question_id": q_id,
            "correct": is_correct,
            "student_answer": student_answer,
            "correct_answer": correct_answer
        })
    
    # Calculate percentages
    analysis = []
    for topic, stats in topic_stats.items():
        percentage = (stats["correct"] / stats["total"] * 100) if stats["total"] > 0 else 0
        analysis.append({
            "topic": topic,
            "correct": stats["correct"],
            "total": stats["total"],
            "percentage": round(percentage, 1)
        })
    
    return analysis