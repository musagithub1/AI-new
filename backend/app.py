"""
Flask API server for the AI Quiz Generator
"""

import os
import uuid
import traceback  # Import traceback at the top
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

# Assuming workflow.py is in the same directory
from workflow import quiz_app

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = "/tmp/quiz_uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# In-memory storage for job states
job_states = {}


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "AI Quiz Generator API"})


@app.route('/upload_document', methods=['POST'])
def upload_document():
    """
    Upload a PDF document and initialize a new quiz generation job
    
    Returns:
        JSON with job_id
    """
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"error": "Empty filename"}), 400
        
        if not file.filename.endswith('.pdf'):
            return jsonify({"error": "Only PDF files are supported"}), 400
        
        job_id = str(uuid.uuid4())
        
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{job_id}_{filename}")
        file.save(file_path)
        
        print(f"[upload_document] File saved: {file_path} for job {job_id}")
        
        job_states[job_id] = {
            "file_path": file_path,
            "status": "uploaded"
        }
        
        return jsonify({
            "job_id": job_id,
            "filename": filename,
            "message": "File uploaded successfully"
        }), 200
        
    except Exception as e:
        print(f"[upload_document] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/start_baseline_quiz', methods=['POST'])
def start_baseline_quiz():
    """
    Start the baseline quiz generation process
    """
    try:
        data = request.get_json()
        job_id = data.get("job_id")
        
        if not job_id or job_id not in job_states:
            return jsonify({"error": "Invalid job_id"}), 400
        
        file_path = job_states[job_id]["file_path"]
        
        print(f"[start_baseline_quiz] Starting workflow for job {job_id}")
        
        initial_state = {
            "job_id": job_id,
            "file_path": file_path,
        }
        
        config = {"configurable": {"thread_id": job_id}}
        
        actual_state = {}  # Will hold the final, complete state
        for state in quiz_app.stream(initial_state, config, stream_mode="values"):
            print(f"[start_baseline_quiz] State update: {list(state.keys())}")
            actual_state = state  # Overwrite until the last state is captured
        
        # 'actual_state' is now the full, merged state dictionary
        if actual_state:
            # Check for errors
            if actual_state.get("error"):
                return jsonify({"error": actual_state["error"]}), 500
            
            # Store the state for later retrieval
            job_states[job_id]["graph_state"] = actual_state
            job_states[job_id]["status"] = "baseline_quiz_ready"
            
            return jsonify({
                "job_id": job_id,
                "baseline_quiz": actual_state.get("baseline_quiz_json", {}),
                "topics": actual_state.get("extracted_topics", [])
            }), 200
        else:
            return jsonify({"error": "Failed to generate baseline quiz"}), 500
            
    except Exception as e:
        print(f"[start_baseline_quiz] Error: {str(e)}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/submit_results', methods=['POST'])
def submit_results():
    """
    Submit student results and generate personalized quiz
    """
    try:
        data = request.get_json()
        job_id = data.get("job_id")
        results_json = data.get("results_json")
        
        if not job_id or job_id not in job_states:
            return jsonify({"error": "Invalid job_id"}), 400
        
        if not results_json:
            return jsonify({"error": "No results provided"}), 400
        
        print(f"[submit_results] Resuming workflow for job {job_id}")
        
        config = {"configurable": {"thread_id": job_id}}
        
        # --- THIS IS THE FIX ---
        # We must pass the results in a dictionary where the key
        # 'student_results' matches the key in our graph's state.
        input_data = {"student_results": results_json}
        
        actual_state = {}  # Will hold the final, complete state
        
        # Pass the 'input_data' dict as the input to resume the stream
        for state in quiz_app.stream(input_data, config, stream_mode="values"):
            print(f"[submit_results] State update: {list(state.keys())}")
            actual_state = state
        
        # 'actual_state' is now the final, completed state of the graph
        if actual_state:
            # Check for errors
            if actual_state.get("error"):
                return jsonify({"error": actual_state["error"]}), 500
            
            # Store the final state
            job_states[job_id]["graph_state"] = actual_state
            job_states[job_id]["status"] = "completed"
            
            return jsonify({
                "job_id": job_id,
                "student_group": actual_state.get("student_group", ""),
                "analysis_report": actual_state.get("analysis_report", []),
                "personalized_quiz": actual_state.get("personalized_quiz_json", {}),
                "odt_file_path": actual_state.get("odt_file_path", "")
            }), 200
        else:
            return jsonify({"error": "Failed to complete analysis"}), 500
            
    except Exception as e:
        print(f"[submit_results] Error: {str(e)}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/download_quiz', methods=['GET'])
def download_quiz():
    """
    Download the generated ODT quiz file
    """
    try:
        job_id = request.args.get("job_id")
        
        if not job_id or job_id not in job_states:
            return jsonify({"error": "Invalid job_id"}), 400
        
        graph_state = job_states[job_id].get("graph_state")
        if not graph_state:
            return jsonify({"error": "No graph state found"}), 400
        
        odt_file_path = graph_state.get("odt_file_path")
        if not odt_file_path or not os.path.exists(odt_file_path):
            return jsonify({"error": "ODT file not found"}), 404
        
        return send_file(
            odt_file_path,
            as_attachment=True,
            download_name=f"personalized_quiz_{job_id}.odt",
            mimetype="application/vnd.oasis.opendocument.text"
        )
        
    except Exception as e:
        print(f"[download_quiz] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/get_job_status', methods=['GET'])
def get_job_status():
    """
    Get the status of a job
    """
    try:
        job_id = request.args.get("job_id")
        
        if not job_id or job_id not in job_states:
            return jsonify({"error": "Invalid job_id"}), 400
        
        return jsonify({
            "job_id": job_id,
            "status": job_states[job_id].get("status", "unknown")
        }), 200
        
    except Exception as e:
        print(f"[get_job_status] Error: {str(e)}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("WARNING: OPENROUTER_API_KEY not set in environment")
        print("Please create a .env file with your API key")
    
    print("Starting Flask API server...")
    print("Upload folder:", UPLOAD_FOLDER)
    app.run(debug=True, host='0.0.0.0', port=5000)