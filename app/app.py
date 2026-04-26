from flask import Flask, render_template, request, jsonify, redirect, url_for
import pandas as pd
import joblib
import os
import numpy as np
import time
import random
import psutil
from werkzeug.utils import secure_filename
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from model.train_model import train_and_save_model

try:
    import GPUtil
except ImportError:
    GPUtil = None

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load the trained model
model_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'model', 'rf_model.joblib')
try:
    model = joblib.load(model_path)
    print(f"Model loaded successfully from {model_path}")
except FileNotFoundError:
    print(f"Warning: Model not found at {model_path}. Make sure to run train_model.py first.")
    model = None

# --- Page Routes ---

@app.route('/')
def home():
    return render_template('home.html', active_page='home')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', active_page='dashboard')

@app.route('/simulation')
def simulation():
    global latest_dataset
    return render_template('simulation.html', active_page='simulation', dataset=latest_dataset)

@app.route('/dataset')
def dataset():
    # In a real app, you might pass dataset summary info here
    return render_template('dataset.html', active_page='dataset')

@app.route('/model_info')
def model_info():
    return render_template('model.html', active_page='model')

@app.route('/about')
def about():
    return render_template('about.html', active_page='about')

# --- API Endpoints ---

# History buffer for sliding window (t-2, t-1, t)
# Initialized with safe defaults
history_buffer = [
    {'cpu': 0, 'ram': 0, 'gpu': 0},
    {'cpu': 0, 'ram': 0, 'gpu': 0},
    {'cpu': 0, 'ram': 0, 'gpu': 0}
]

# Global storage for the latest uploaded dataset
latest_dataset = None

# Simulation Replay Variables
simulation_index = 0
simulation_df = None
current_csv_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'system_usage.csv')

@app.route('/predict', methods=['POST'])
def predict():
    if model is None:
        return jsonify({'error': 'Model not trained or not found.'}), 500
        
    try:
        # We expect a 9-feature array from the frontend, OR we construct it from history
        data = request.json
        if 'features' in data:
            input_features = np.array([data['features']])
        else:
            # Fallback for manual manual UI prediction without history
            cpu = float(data.get('cpu', 0))
            ram = float(data.get('ram', 0))
            gpu = float(data.get('gpu', 0))
            input_features = np.array([[cpu, ram, gpu, cpu, ram, gpu, cpu, ram, gpu]])
        
        # Predict
        predictions = model.predict(input_features)[0]
        
        return jsonify({
            'next_cpu': round(predictions[0], 2),
            'next_ram': round(predictions[1], 2),
            'next_gpu': round(predictions[2], 2)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/real_time_data', methods=['GET'])
def real_time_data():
    """Fetches actual hardware metrics with sliding window and dynamic variation"""
    # CPU
    cpu = psutil.cpu_percent(interval=0.1)
    
    # RAM
    ram = psutil.virtual_memory().percent
    
    # GPU
    gpu = 0.0
    if GPUtil:
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0].load * 100 # load is 0 to 1
        except Exception:
            pass # Fallback to 0 if error reading GPU
            
    # Add Hackathon Dynamic Variation (Fix 4)
    # If the system is completely idle, the values are too flat. We add a tiny bit of noise.
    cpu = max(0, min(100, cpu + np.random.normal(0, 1.5)))
    ram = max(0, min(100, ram + np.random.normal(0, 0.5)))
    
    # Update History Buffer (Fix 2)
    current_state = {'cpu': round(cpu, 2), 'ram': round(ram, 2), 'gpu': round(gpu, 2)}
    history_buffer.pop(0) # Remove oldest
    history_buffer.append(current_state) # Add newest
    
    # Flatten history for prediction: [CPU_t-2, RAM_t-2, GPU_t-2, CPU_t-1, RAM_t-1, GPU_t-1, CPU_t, RAM_t, GPU_t]
    features = []
    for state in history_buffer:
        features.extend([state['cpu'], state['ram'], state['gpu']])
            
    return jsonify({
        'cpu': current_state['cpu'],
        'ram': current_state['ram'],
        'gpu': current_state['gpu'],
        'features': features,
        'timestamp': time.strftime("%H:%M:%S")
    })

@app.route('/simulate_data', methods=['GET'])
def simulate_data():
    """Replays the historical CSV dataset row by row"""
    global simulation_index, simulation_df
    
    # Load dataset if not loaded
    if simulation_df is None:
        try:
            simulation_df = pd.read_csv(current_csv_path)
            
            # --- FORCE CLEAN COLUMN NAMES (User Requirement) ---
            simulation_df.columns = simulation_df.columns.str.strip().str.upper()
            
            print("--- DEBUG: Simulation Data Loaded ---")
            print(f"File: {current_csv_path}")
            print(f"Columns: {simulation_df.columns.tolist()}")
            print(simulation_df.head())
            
            # Remove any '%' symbols and force to numeric
            for col in simulation_df.columns:
                if simulation_df[col].dtype == object:
                    simulation_df[col] = simulation_df[col].astype(str).str.replace('%', '', regex=False)
                simulation_df[col] = pd.to_numeric(simulation_df[col], errors='coerce')
                
            # Fill missing values with 0
            simulation_df = simulation_df.fillna(0)
        except Exception as e:
            return jsonify({'error': f'Could not load simulation data: {str(e)}'}), 500
            
    if simulation_df.empty:
        return jsonify({'error': 'Simulation data is empty.'}), 500
        
    # Get the current row and force it to float
    row = simulation_df.iloc[simulation_index]
    
    # Flexible column detection (Standardized to UPPER CASE)
    # We look for exact matches or partial matches
    def get_val(prefixes, default=0.0):
        for p in prefixes:
            p = p.upper()
            if p in row: return float(row[p])
            # Fallback to searching for the prefix in any column name
            for col in simulation_df.columns:
                if p in col: return float(row[col])
        return default

    cpu = get_val(['CPU_T', 'CPU'], 50.0)
    ram = get_val(['RAM_T', 'RAM'], 50.0)
    gpu = get_val(['GPU_T', 'GPU'], 0.0)
    
    # Extract features for prediction
    features = [
        get_val(['CPU_T-2'], cpu), get_val(['RAM_T-2'], ram), get_val(['GPU_T-2'], gpu),
        get_val(['CPU_T-1'], cpu), get_val(['RAM_T-1'], ram), get_val(['GPU_T-1'], gpu),
        cpu, ram, gpu
    ]
    
    # Increment index and loop if necessary
    simulation_index = (simulation_index + 1) % len(simulation_df)
        
    return jsonify({
        'cpu': round(cpu, 2),
        'ram': round(ram, 2),
        'gpu': round(gpu, 2),
        'features': features,
        'timestamp': time.strftime("%H:%M:%S")
    })

@app.route('/upload_dataset', methods=['POST'])
def upload_dataset():
    if 'file' not in request.files:
        return redirect(url_for('home'))
    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('home'))
        
    if file and file.filename.endswith('.csv'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # Read using pandas
            df = pd.read_csv(filepath)
            
            # Normalize column names (strip spaces, convert to uppercase)
            df.columns = df.columns.str.strip().str.upper()
            
            # Map columns to: CPU, RAM, GPU
            mapping = {}
            for col in df.columns:
                if 'CPU' in col: mapping[col] = 'CPU'
                elif 'RAM' in col or 'MEMORY' in col: mapping[col] = 'RAM'
                elif 'GPU' in col: mapping[col] = 'GPU'
            
            df = df.rename(columns=mapping)
            
            # Ensure we only keep the required columns if they exist
            cols_to_keep = [c for c in ['CPU', 'RAM', 'GPU'] if c in df.columns]
            df = df[cols_to_keep]
            
            # Convert values to numeric (remove % signs)
            for col in df.columns:
                df[col] = pd.to_numeric(df[col].astype(str).str.replace('%', '', regex=False), errors='coerce').fillna(0)
            
            # Store dataset in server memory
            global latest_dataset, simulation_df, simulation_index, current_csv_path
            latest_dataset = df.to_dict(orient='records')
            
            # Also sync with the legacy simulation replay if needed (optional but good for consistency)
            simulation_df = df
            simulation_index = 0
            current_csv_path = filepath
            
            # Retrain model in background if desired (keeping existing functionality but prioritizing redirect)
            try:
                train_and_save_model(filepath)
            except:
                pass
            
            print(f"Dataset {filename} processed and stored. Redirecting to simulation.")
            return redirect(url_for('simulation'))
            
        except Exception as e:
            print(f"Error processing upload: {e}")
            return redirect(url_for('home'))
    else:
        return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
