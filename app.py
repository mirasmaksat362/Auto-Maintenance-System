from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/vehicles")
def vehicles():
    return render_template("vehicles.html")


@app.route("/maintenance")
def maintenance():
    return render_template("maintenance.html")


@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/notifications")
def notifications():
    return render_template("notifications.html")


@app.route("/reports")
def reports():
    return render_template("reports.html")


@app.route("/ai")
def ai_assistant():
    return render_template("ai.html")


if __name__ == "__main__":
    app.run(debug=True)
