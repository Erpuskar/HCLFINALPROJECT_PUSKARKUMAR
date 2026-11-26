# HR Employee Attrition Dashboard

## Files
- `app.py` — Streamlit dashboard source code
- `Cleaned_HR_Attrition_Dataset.csv` — cleaned dataset used by default
- `requirements.txt` — Python dependencies

## Run locally (Mac / Windows)
1. Open Terminal in this folder.
2. Create and activate a virtual environment (recommended):

   **Mac/Linux**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   **Windows**
   ```bash
   python -m venv venv
   venv\\Scripts\\activate
   ```

3. Install packages:
   ```bash
   pip install -r requirements.txt
   ```

4. Start the dashboard:
   ```bash
   streamlit run app.py
   ```

5. Streamlit will open the dashboard in your browser, usually at `http://localhost:8501`.

You can upload another CSV or Excel dataset from the sidebar. The default dashboard uses the cleaned HR attrition CSV.
