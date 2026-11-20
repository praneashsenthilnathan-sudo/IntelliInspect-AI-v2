IntelliInspect AI - Intelligent Evidence Selection System
=========================================================

Quick Start in PyCharm:
1. Extract IntelliInspect_AI.zip
2. Open the extracted IntelliInspect_AI folder in PyCharm (File -> Open)
3. Configure Python Interpreter (Python 3.12 / 3.13 recommended for scikit-learn)
4. Run in PyCharm Terminal:
   pip install -r requirements.txt
5. Place ai4i2020.csv inside datasets/
6. Run preprocessing & model training:
   python backend/preprocessing.py
   python backend/train_model.py
7. Start the web app:
   python backend/app.py
8. Open http://127.0.0.1:5000 in your browser.
