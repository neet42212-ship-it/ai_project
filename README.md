# Lab Resource Usage Prediction during Hackathons

This project is an end-to-end AI system designed to predict future lab resource usage (CPU %, RAM %, GPU %) based on historical time-series data during hackathon events. It features a modern, interactive web dashboard built with Flask and Chart.js.

## Project Structure

- `data/data_generator.py`: Generates synthetic time-series data mimicking realistic system workloads.
- `model/train_model.py`: Trains a Random Forest Regressor on the generated data and saves the model.
- `app/app.py`: The Flask backend that serves the UI and provides API endpoints for prediction and live simulation.
- `app/templates/index.html`: The modern dashboard UI built with Bootstrap 5.
- `app/static/`: Contains custom CSS and Chart.js JavaScript logic.

## Setup Instructions

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate Data:**
   Run the data generator to create the `system_usage.csv` dataset.
   ```bash
   python data/data_generator.py
   ```

3. **Train the Model:**
   Train the Random Forest model and save it to `model/rf_model.joblib`.
   ```bash
   python model/train_model.py
   ```

4. **Run the Dashboard:**
   Start the Flask application.
   ```bash
   python app/app.py
   ```

5. **View the Application:**
   Open your browser and navigate to `http://127.0.0.1:5000/`.

## Features
- **Predictive Modeling**: Uses `scikit-learn`'s `RandomForestRegressor` for multi-output regression.
- **Interactive Dashboard**: Modern dark-mode UI with glassmorphism design.
- **Real-Time Simulation**: Live charts that update dynamically to visualize Actual vs Predicted usage trends.
