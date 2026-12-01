import os
import sqlite3
import joblib
import pandas as pd
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from evidence_selector import select_optimal_evidence, INSPECTION_METHODS

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "frontend", "static")
DB_PATH = os.path.join(BASE_DIR, "intelliinspect.db")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "best_model.joblib")
PREPROCESSOR_PATH = os.path.join(os.path.dirname(__file__), "processed", "preprocessor.joblib")

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
app.secret_key = "intelliinspect-super-secret-key"

ml_model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None
preprocessor = joblib.load(PREPROCESSOR_PATH) if os.path.exists(PREPROCESSOR_PATH) else None


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                default_budget REAL DEFAULT 100,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS inspections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                product_id TEXT NOT NULL,
                device_category TEXT NOT NULL,
                machine_type TEXT NOT NULL,
                prediction TEXT NOT NULL,
                model_used TEXT NOT NULL,
                probability REAL NOT NULL,
                budget REAL NOT NULL,
                recommended_evidence TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                is_read INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        conn.commit()


init_db()


def predict_failure_probability(machine_type, air_temp, process_temp, rpm, torque, tool_wear):
    if ml_model is not None and preprocessor is not None:
        df = pd.DataFrame([{
            "Type": machine_type,
            "Air temperature [K]": air_temp,
            "Process temperature [K]": process_temp,
            "Rotational speed [rpm]": rpm,
            "Torque [Nm]": torque,
            "Tool wear [min]": tool_wear,
        }])
        X_proc = preprocessor.transform(df)
        prob = float(ml_model.predict_proba(X_proc)[0][1])
        return prob, "Random Forest (AI4I 2020)"

    risk = 0.08
    if (process_temp - air_temp) < 8.6 and rpm < 1380:
        risk += 0.45
    if torque > 55 or torque < 12:
        risk += 0.30
    if tool_wear > 180:
        risk += 0.28
    if rpm > 2400 or rpm < 1200:
        risk += 0.22
    if process_temp > 312:
        risk += 0.18
    return min(0.96, round(risk, 4)), "Intelligent Heuristic Engine"


def evaluate_symptoms(symptoms):
    weights = {
        "overheating": 0.34,
        "vibration": 0.32,
        "noise": 0.24,
        "burning_smell": 0.42,
        "slow_speed": 0.22,
    }
    if not symptoms or "healthy" in symptoms:
        return 0.07, "Healthy / Normal"

    risk = 0.12 + sum(weights.get(s, 0.15) for s in symptoms)
    prob = min(0.95, round(risk, 4))

    if "burning_smell" in symptoms or "overheating" in symptoms:
        fault_type = "Thermal / Winding Overheat Risk"
    elif "vibration" in symptoms or "noise" in symptoms:
        fault_type = "Bearing / Shaft Mechanical Wear"
    else:
        fault_type = "Power / Load Irregularity"

    return prob, fault_type


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template(
        "index.html",
        user_name=session.get("user_name", "User"),
        user_email=session.get("user_email", ""),
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            return redirect(url_for("index"))
        return render_template("login.html", error="Invalid email or password.")

    return render_template("login.html", success=request.args.get("success"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if password != confirm_password:
            return render_template("signup.html", error="Passwords do not match.")

        try:
            with get_db() as conn:
                cur = conn.execute(
                    "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                    (full_name, email, generate_password_hash(password)),
                )
                conn.execute(
                    "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                    (cur.lastrowid, "Welcome to IntelliInspect AI! Try No-Numbers Symptom Check or Chatbot."),
                )
                conn.commit()
            return redirect(url_for("login", success="Account created! Please sign in."))
        except sqlite3.IntegrityError:
            return render_template("signup.html", error="An account with this email already exists.")

    return render_template("signup.html")


@app.route("/api/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    new_password = data.get("new_password", "")
    if not email or len(new_password) < 6:
        return jsonify({"error": "Valid email and password (min 6 chars) required."}), 400

    with get_db() as conn:
        user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if not user:
            return jsonify({"error": "No account found with that email."}), 404
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?",
            (generate_password_hash(new_password), email),
        )
        conn.commit()
    return jsonify({"message": "Password updated successfully! You can now sign in."})


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/api/predict", methods=["POST"])
def predict():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() or {}
    product_id = data.get("product_id", "MOTOR-001").strip()
    device_category = data.get("device_category", "electric_motor")
    machine_type = data.get("machine_type", "M")
    air_temp = float(data.get("air_temp", 298.1))
    process_temp = float(data.get("process_temp", 308.6))
    rpm = float(data.get("rpm", 1500))
    torque = float(data.get("torque", 40))
    tool_wear = float(data.get("tool_wear", 100))
    budget = float(data.get("budget", 100))

    prob, model_used = predict_failure_probability(
        machine_type, air_temp, process_temp, rpm, torque, tool_wear
    )
    prediction = "Potential Failure" if prob >= 0.45 else "Healthy / Normal"

    evidence_plan = select_optimal_evidence(
        budget=budget, failure_probability=prob, device_type=device_category
    )
    method_names = ", ".join(m["name"] for m in evidence_plan["recommended_methods"]) or "None within budget"

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO inspections
            (user_id, product_id, device_category, machine_type, prediction, model_used, probability, budget, recommended_evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                product_id,
                device_category,
                machine_type,
                prediction,
                model_used,
                round(prob * 100, 2),
                budget,
                method_names,
            ),
        )
        if prediction == "Potential Failure":
            conn.execute(
                "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                (
                    session["user_id"],
                    f"⚠️ Fault Alert on {product_id} ({round(prob*100,1)}% risk). Recommended: {method_names}",
                ),
            )
        conn.commit()

    return jsonify({
        "product_id": product_id,
        "device_category": device_category,
        "prediction": prediction,
        "probability_pct": round(prob * 100, 2),
        "model_used": model_used,
        "evidence_plan": evidence_plan,
    })


@app.route("/api/symptom-predict", methods=["POST"])
def symptom_predict():
    """Predict fault without requiring numerical sensor values."""
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json() or {}
    product_id = data.get("product_id", "MOTOR-EASY-01").strip()
    device_category = data.get("device_category", "electric_motor")
    symptoms = data.get("symptoms", [])
    budget = float(data.get("budget", 100))

    prob, fault_label = evaluate_symptoms(symptoms)
    prediction = "Potential Failure" if prob >= 0.45 else "Healthy / Normal"

    evidence_plan = select_optimal_evidence(
        budget=budget, failure_probability=prob, device_type=device_category
    )
    method_names = ", ".join(m["name"] for m in evidence_plan["recommended_methods"]) or "Visual Inspection"

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO inspections
            (user_id, product_id, device_category, machine_type, prediction, model_used, probability, budget, recommended_evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                product_id,
                device_category,
                "Symptom-AI",
                prediction,
                f"Symptom Evidence AI ({fault_label})",
                round(prob * 100, 2),
                budget,
                method_names,
            ),
        )
        if prediction == "Potential Failure":
            conn.execute(
                "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                (
                    session["user_id"],
                    f"⚠️ Symptom Alert on {product_id}: {fault_label} ({round(prob*100,1)}% risk). Next: {method_names}",
                ),
            )
        conn.commit()

    return jsonify({
        "product_id": product_id,
        "device_category": device_category,
        "prediction": prediction,
        "fault_label": fault_label,
        "probability_pct": round(prob * 100, 2),
        "model_used": f"No-Meter Symptom AI ({fault_label})",
        "evidence_plan": evidence_plan,
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    """Conversational AI Assistant for guided fault check & user help."""
    data = request.get_json() or {}
    msg = data.get("message", "").strip().lower()
    state = data.get("state") or {"step": 0, "symptoms": []}
    step = state.get("step", 0)
    symptoms = list(state.get("symptoms", []))

    # Start or continue guided 3-question diagnosis
    if "check motor" in msg or "diagnose" in msg or "without values" in msg or "start check" in msg:
        return jsonify({
            "reply": "Sure! No numbers needed. Let's check your machine in 3 quick taps.\n\n**Question 1/3:** Does the motor/machine feel unusually **hot** or overheating?",
            "state": {"step": 1, "symptoms": []},
            "quick_replies": ["Yes, it's hot 🔥", "No, normal temp ✅"],
        })

    if step == 1:
        if "yes" in msg or "hot" in msg:
            symptoms.append("overheating")
        return jsonify({
            "reply": "**Question 2/3:** Do you hear **loud noise** or feel **heavy shaking / vibration**?",
            "state": {"step": 2, "symptoms": symptoms},
            "quick_replies": ["Yes, noise/shaking 📳", "No, smooth ✅"],
        })

    if step == 2:
        if "yes" in msg or "noise" in msg or "shak" in msg:
            symptoms.extend(["vibration", "noise"])
        return jsonify({
            "reply": "**Question 3/3:** Is there any **burning smell**, smoke, or slow starting?",
            "state": {"step": 3, "symptoms": symptoms},
            "quick_replies": ["Yes, smell/slow 💨", "No, looks fine ✅"],
        })

    if step == 3:
        if "yes" in msg or "smell" in msg or "slow" in msg:
            symptoms.append("burning_smell")
        prob, fault_label = evaluate_symptoms(symptoms)
        plan = select_optimal_evidence(budget=100, failure_probability=prob, device_type="electric_motor")
        top_test = plan["recommended_methods"][0]["name"] if plan["recommended_methods"] else "Visual Inspection"
        top_cost = plan["recommended_methods"][0]["cost"] if plan["recommended_methods"] else 20

        if prob >= 0.45:
            reply = (
                f"🚨 **Fault Risk Detected ({round(prob*100)}%): {fault_label}**\n\n"
                f"🧠 **Smart Next Step (Budget ₹100):** Do a **{top_test} (₹{top_cost})** first to confirm before opening the machine."
            )
        else:
            reply = (
                f"✅ **Machine Looks Healthy ({round(prob*100)}% risk)**\n\n"
                f"No critical symptoms found. Safe to continue normal operation!"
            )
        return jsonify({
            "reply": reply,
            "state": {"step": 0, "symptoms": []},
            "quick_replies": ["🔍 Check Another Machine", "🧠 How Evidence AI Works?"],
        })

    # General FAQ responses
    if "evidence" in msg or "how" in msg:
        reply = (
            "🧠 **How Intelligent Evidence Selection Works:**\n"
            "Instead of running all expensive tests (₹250+), IntelliInspect AI checks uncertainty and picks only the **highest-value test within your ₹ budget** (like Thermal ₹60 or Vibration ₹80), saving ~60% cost!"
        )
    elif "cost" in msg or "budget" in msg or "price" in msg:
        reply = (
            "💰 **Available Inspection Costs:**\n"
            "• Visual Check: ₹20\n• Oscilloscope Ripple: ₹40\n• Oil Check: ₹50\n• Thermal Scan: ₹60\n• Vibration Analysis: ₹80"
        )
    elif "torque" in msg or "rpm" in msg or "kelvin" in msg:
        reply = (
            "💡 Don't worry about technical units! Switch to **🗣️ Easy Mode (No Numbers)** on the New Inspection page, or click **🔍 Check Motor Without Values** right here."
        )
    else:
        reply = (
            "👋 Vanakkam! I am **IntelliBot**, your AI Inspection Assistant.\n"
            "I can diagnose your motor/engine **without any sensor numbers** in 3 quick questions, or explain any test!"
        )

    return jsonify({
        "reply": reply,
        "state": {"step": 0, "symptoms": []},
        "quick_replies": ["🔍 Check Motor Without Values", "🧠 How Evidence AI Works?", "💰 Test Costs"],
    })


@app.route("/api/history", methods=["GET"])
def get_history():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM inspections WHERE user_id = ? ORDER BY created_at DESC",
            (session["user_id"],),
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC",
            (session["user_id"],),
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/notifications/read", methods=["POST"])
def mark_notifications_read():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    with get_db() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (session["user_id"],))
        conn.commit()
    return jsonify({"status": "ok"})


@app.route("/api/evidence-plan", methods=["POST"])
def evidence_plan():
    data = request.get_json() or {}
    budget = float(data.get("budget", 100))
    failure_prob = float(data.get("failure_probability", 50)) / 100.0
    device_type = data.get("device_type", "electric_motor")
    return jsonify(select_optimal_evidence(budget, failure_prob, device_type))


@app.route("/api/profile", methods=["POST"])
def update_profile():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json() or {}
    full_name = data.get("full_name", "").strip()
    if not full_name:
        return jsonify({"error": "Name cannot be empty"}), 400
    with get_db() as conn:
        conn.execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, session["user_id"]))
        conn.commit()
    session["user_name"] = full_name
    return jsonify({"message": "Profile updated successfully!", "full_name": full_name})


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)