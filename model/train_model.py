import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score, mean_absolute_error
import joblib
import os

def train_and_save_model(data_path=None):
    if data_path is None:
        data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'system_usage.csv')
        
    print(f"Loading time-series data from {data_path}...")
    
    if not os.path.exists(data_path):
        print(f"Error: Dataset not found at {data_path}.")
        return None

    df = pd.read_csv(data_path)
    
    # --- FORCE CLEAN COLUMN NAMES (User Requirement) ---
    df.columns = df.columns.str.strip().str.upper()
    
    # Clean values
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str).str.replace('%', '', regex=False)
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df = df.fillna(0)

    # 9 Features (t-2, t-1, t)
    feature_cols = [
        'CPU_T-2', 'RAM_T-2', 'GPU_T-2',
        'CPU_T-1', 'RAM_T-1', 'GPU_T-1',
        'CPU_T', 'RAM_T', 'GPU_T'
    ]
    
    # If the uploaded CSV doesn't have the sliding window features, we must generate them
    if not all(col in df.columns for col in feature_cols):
        print("Sliding window features missing. Generating them from CPU, RAM, GPU columns...")
        # Assuming the CSV has CPU, RAM, GPU or similar columns
        cpu_col = next((col for col in df.columns if 'cpu' in col.lower()), None)
        ram_col = next((col for col in df.columns if 'ram' in col.lower()), None)
        gpu_col = next((col for col in df.columns if 'gpu' in col.lower()), None)
        
        # Fallbacks for missing columns
        if not cpu_col:
            df['cpu'] = 50.0
            cpu_col = 'cpu'
        if not ram_col:
            df['ram'] = 50.0
            ram_col = 'ram'
        if not gpu_col:
            print("GPU column missing. Creating a dummy GPU column with 0s.")
            df['gpu'] = 0.0
            gpu_col = 'gpu'
            
        df['CPU_T-2'] = df[cpu_col].shift(2)
        df['RAM_T-2'] = df[ram_col].shift(2)
        df['GPU_T-2'] = df[gpu_col].shift(2)
        
        df['CPU_T-1'] = df[cpu_col].shift(1)
        df['RAM_T-1'] = df[ram_col].shift(1)
        df['GPU_T-1'] = df[gpu_col].shift(1)
        
        df['CPU_T'] = df[cpu_col]
        df['RAM_T'] = df[ram_col]
        df['GPU_T'] = df[gpu_col]
        
        df['TARGET_CPU'] = df[cpu_col].shift(-1)
        df['TARGET_RAM'] = df[ram_col].shift(-1)
        df['TARGET_GPU'] = df[gpu_col].shift(-1)
        
        df.dropna(inplace=True)

    # 3 Targets (t+1)
    target_cols = ['TARGET_CPU', 'TARGET_RAM', 'TARGET_GPU']

    # Overwrite the default dataset with the active processed dataset
    active_data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'system_usage.csv')
    df[feature_cols + target_cols].round(2).to_csv(active_data_path, index=False)
    print(f"Active dataset overwritten at {active_data_path}")

    X = df[feature_cols]
    y = df[target_cols]

    print("Splitting dataset...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    print("Training Time-Series Random Forest Regressor...")
    model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    print("Evaluating model...")
    y_pred = model.predict(X_test)
    
    metrics = {}
    for i, target in enumerate(['CPU', 'RAM', 'GPU']):
        r2 = r2_score(y_test.iloc[:, i], y_pred[:, i])
        mae = mean_absolute_error(y_test.iloc[:, i], y_pred[:, i])
        metrics[f'{target}_r2'] = r2
        print(f"\nTarget: Next {target} Usage")
        print(f"R² Score: {r2:.4f}")
        print(f"MAE:      {mae:.4f}")

    r2_overall = r2_score(y_test, y_pred)
    mae_overall = mean_absolute_error(y_test, y_pred)
    metrics['overall_r2'] = r2_overall
    metrics['overall_mae'] = mae_overall
    
    print("\n--- Overall Performance ---")
    print(f"Overall R² Score: {r2_overall:.4f}")
    print(f"Overall MAE:      {mae_overall:.4f}")

    model_dir = os.path.dirname(__file__)
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, 'rf_model.joblib')
    
    print(f"\nSaving model to {model_path}...")
    joblib.dump(model, model_path)
    print("Model saved successfully. Ready for inference!")
    
    # Return preview data for the frontend table
    preview_df = df[['CPU_T', 'RAM_T', 'GPU_T', 'TARGET_CPU', 'TARGET_RAM', 'TARGET_GPU']].head(5)
    metrics['preview'] = preview_df.to_dict(orient='records')
    
    return metrics

if __name__ == "__main__":
    train_and_save_model()
