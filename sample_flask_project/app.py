from flask import Flask

app = Flask(__name__)


@app.route("/")
def index():
    return """
    <div style="font-family: Segoe UI, sans-serif; text-align: center; margin-top: 80px;">
        <h1 style="color: #2DD4BF;">Flask is Running Inside PYTHON FLASK LAUNCHER!</h1>
        <p>Headless background execution active with zero CMD windows.</p>
    </div>
    """


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
