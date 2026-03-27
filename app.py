from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import pickle

app = Flask(__name__)
app.secret_key = "secret"

model = pickle.load(open("model.pkl", "rb"))

def get_db():
    return sqlite3.connect("database.db")


# ================= LOGIN =================
@app.route("/")
def login():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def do_login():
    email = request.form["email"]
    password = request.form["password"]

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE email=? AND password=?",
        (email, password)
    ).fetchone()

    if user:
        session["user"] = user[0]
        return redirect("/dashboard")

    return "Invalid login"


# ================= SIGNUP =================
@app.route("/signup")
def signup():
    return render_template("signup.html")


@app.route("/register", methods=["POST"])
def register():
    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]

    conn = get_db()
    conn.execute(
        "INSERT INTO users(name,email,password) VALUES(?,?,?)",
        (name, email, password)
    )
    conn.commit()

    return redirect("/")


# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# ================= LOAN FORM =================
@app.route("/loan_form")
def loan_form():
    return render_template("loan_form.html")


# ================= PREDICT =================
@app.route("/predict", methods=["POST"])
def predict():

    features = [
        int(request.form["dependents"]),
        int(request.form["education"]),
        int(request.form["self_employed"]),
        int(request.form["income"]),
        int(request.form["loan_amount"]),
        int(request.form["loan_term"]),
        int(request.form["cibil"]),
        int(request.form["res_assets"]),
        int(request.form["com_assets"]),
        int(request.form["lux_assets"]),
        int(request.form["bank_assets"])
    ]

    prediction = model.predict([features])[0]
    probability = model.predict_proba([features])[0][1]

    # 🔥 Improved Explanation (rule-based)
    if prediction == 1:
        result = "Loan Approved"
        reason = f"""
        • Strong CIBIL score ({features[6]})
        • Income supports loan amount
        • Assets indicate financial stability
        """
    else:
        result = "Loan Rejected"
        reason = f"""
        • Low CIBIL score ({features[6]})
        • Loan amount too high compared to income
        • Financial risk is high
        """

    # Save in DB
    conn = get_db()
    conn.execute("""
        INSERT INTO applications(user_id, income, loan_amount, cibil_score, result, probability)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["user"],
        features[3],
        features[4],
        features[6],
        result,
        probability
    ))
    conn.commit()

    return render_template(
        "result.html",
        result=result,
        probability=round(probability * 100, 2),
        reason=reason
    )


# ================= VIEW APPLICATIONS =================
@app.route("/applications")
def applications():

    conn = get_db()
    data = conn.execute(
        "SELECT * FROM applications WHERE user_id=?",
        (session["user"],)
    ).fetchall()

    return render_template("applications.html", data=data)


# ================= API =================
@app.route("/api/predict", methods=["POST"])
def api_predict():

    data = request.get_json()

    features = [
        data["dependents"],
        data["education"],
        data["self_employed"],
        data["income"],
        data["loan_amount"],
        data["loan_term"],
        data["cibil"],
        data["res_assets"],
        data["com_assets"],
        data["lux_assets"],
        data["bank_assets"]
    ]

    prediction = model.predict([features])[0]
    probability = model.predict_proba([features])[0][1]

    result = "Approved" if prediction == 1 else "Rejected"

    return jsonify({
        "prediction": result,
        "probability": round(probability, 2)
    })


# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)