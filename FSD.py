from flask import Flask, request, redirect, session, jsonify, render_template_string
import sqlite3

app = Flask(__name__)
app.secret_key = "pro_secret"

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('pro_feedback.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    password TEXT,
                    role TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student TEXT,
                    subject TEXT,
                    rating INTEGER,
                    comment TEXT,
                    sentiment TEXT)''')

    c.execute("INSERT OR IGNORE INTO users (id, username, password, role) VALUES (1,'admin','admin','admin')")
    c.execute("INSERT OR IGNORE INTO users (id, username, password, role) VALUES (2,'student','student','student')")

    conn.commit()
    conn.close()

init_db()

# ---------------- AI SENTIMENT ----------------
def analyze_sentiment(text):
    text = text.lower()
    if any(word in text for word in ["good", "excellent", "great"]):
        return "Positive 😊"
    elif any(word in text for word in ["bad", "poor", "worst"]):
        return "Negative 😡"
    else:
        return "Neutral 😐"

# ---------------- LOGIN PAGE ----------------
login_page = """
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
<div class="container mt-5">
<h2 class="text-center">College Feedback System</h2>
<form method="POST" class="card p-4 shadow">
<input name="username" class="form-control mb-3" placeholder="Username" required>
<input name="password" type="password" class="form-control mb-3" placeholder="Password" required>
<button class="btn btn-primary w-100">Login</button>
</form>
</div>
"""

# ---------------- STUDENT PAGE ----------------
student_page = """
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
<div class="container mt-5">
<h2>Submit Feedback</h2>

<form id="feedbackForm" class="card p-4 shadow">
<input name="subject" class="form-control mb-3" placeholder="Subject" required>

<select name="rating" class="form-control mb-3">
<option value="5">Excellent</option>
<option value="4">Good</option>
<option value="3">Average</option>
<option value="2">Poor</option>
<option value="1">Very Poor</option>
</select>

<textarea name="comment" class="form-control mb-3" placeholder="Your feedback"></textarea>

<button class="btn btn-success">Submit</button>
</form>

<br>
<a href="/logout" class="btn btn-danger">Logout</a>
</div>

<script>
document.getElementById("feedbackForm").onsubmit = async (e) => {
    e.preventDefault();
    let formData = new FormData(e.target);

    let res = await fetch('/submit_feedback', {
        method: 'POST',
        body: formData
    });

    let data = await res.json();
    alert("Submitted! Sentiment: " + data.sentiment);
    location.reload();
}
</script>
"""

# ---------------- ADMIN PAGE ----------------
admin_page = """
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<div class="container mt-5">
<h2>Admin Dashboard</h2>

<canvas id="chart"></canvas>

<h3 class="mt-4">All Feedback</h3>
<table class="table table-bordered">
<tr>
<th>Student</th><th>Subject</th><th>Rating</th><th>Comment</th><th>Sentiment</th>
</tr>
{% for f in feedbacks %}
<tr>
<td>{{f[1]}}</td>
<td>{{f[2]}}</td>
<td>{{f[3]}}</td>
<td>{{f[4]}}</td>
<td>{{f[5]}}</td>
</tr>
{% endfor %}
</table>

<a href="/logout" class="btn btn-danger">Logout</a>
</div>

<script>
let labels = {{labels|safe}};
let values = {{values|safe}};

new Chart(document.getElementById('chart'), {
    type: 'bar',
    data: {
        labels: labels,
        datasets: [{
            label: 'Average Rating',
            data: values
        }]
    }
});
</script>
"""

# ---------------- ROUTES ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form['username']
        pwd = request.form['password']

        conn = sqlite3.connect('pro_feedback.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (user, pwd))
        result = c.fetchone()
        conn.close()

        if result:
            session['user'] = user
            session['role'] = result[3]

            return redirect('/admin' if result[3]=='admin' else '/student')

    return render_template_string(login_page)

@app.route('/student')
def student():
    return render_template_string(student_page)

@app.route('/submit_feedback', methods=['POST'])
def submit_feedback():
    subject = request.form['subject']
    rating = request.form['rating']
    comment = request.form['comment']

    sentiment = analyze_sentiment(comment)

    conn = sqlite3.connect('pro_feedback.db')
    c = conn.cursor()
    c.execute("INSERT INTO feedback (student, subject, rating, comment, sentiment) VALUES (?,?,?,?,?)",
              (session['user'], subject, rating, comment, sentiment))
    conn.commit()
    conn.close()

    return jsonify({"sentiment": sentiment})

@app.route('/admin')
def admin():
    conn = sqlite3.connect('pro_feedback.db')
    c = conn.cursor()

    c.execute("SELECT subject, AVG(rating) FROM feedback GROUP BY subject")
    data = c.fetchall()

    labels = [d[0] for d in data]
    values = [round(d[1],2) for d in data]

    c.execute("SELECT * FROM feedback")
    feedbacks = c.fetchall()

    conn.close()

    return render_template_string(admin_page, labels=labels, values=values, feedbacks=feedbacks)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)