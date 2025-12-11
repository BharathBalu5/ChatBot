import os
from flask import Flask, request, jsonify, render_template
from flask_pymongo import PyMongo
import google.generativeai as genai
from dotenv import load_dotenv

# 1. Load .env from this folder
# -------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH)

app = Flask(__name__)

# -------------------------
# 2. MongoDB (local)
# -------------------------
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/myenv_python")
app.config["MONGO_URI"] = MONGO_URI
mongo = PyMongo(app)

# -------------------------
# 3. Gemini configuration
# -------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
print("GEMINI_API_KEY present?:", bool(GEMINI_API_KEY))
print("GEMINI_API_KEY first 5 chars (for debug):", GEMINI_API_KEY[:5] if GEMINI_API_KEY else None)

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set! Check your .env file.")

genai.configure(api_key=GEMINI_API_KEY)

# global model
model = genai.GenerativeModel("gemini-2.5-flash")

@app.route("/")
def home():
    """Serve the chat UI."""
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    """Handle chat messages from frontend."""
    data = request.get_json()
    user_input = data.get("message") if data else None

    if not user_input:
        return jsonify({"error": "No message provided"}), 400

    # ---- A. Call Gemini directly (no history) ----
    try:
        response = model.generate_content(user_input)
        bot_reply = response.text
    except Exception as e:
        # print full error in terminal
        import traceback
        print("=== GEMINI ERROR START ===")
        traceback.print_exc()
        print("=== GEMINI ERROR END ===")

        # send debug back to browser so YOU can see what went wrong
        return jsonify({
            "response": f"DEBUG: Gemini error: {repr(e)}"
        }), 500

    # ---- B. Save to Mongo (optional) ----
    try:
        mongo.db.chats.insert_one({
            "user_msg": user_input,
            "bot_response": bot_reply
        })
    except Exception as e:
        print("Mongo insert error:", e)

    return jsonify({"response": bot_reply})


# For AWS Elastic Beanstalk, it expects `application`
application = app

if __name__ == "__main__":
    # For local development
    app.run(debug=True)
