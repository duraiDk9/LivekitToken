import datetime
import os
from flask import Flask, jsonify, request
from livekit import api
from dotenv import load_dotenv


load_dotenv()

app = Flask(__name__)


def generate_livekit_token(identity: str, room: str, ttl_minutes: int = 60) -> str:
    token = (
        api.AccessToken(
            api_key=os.getenv("LIVEKIT_API_KEY"),
            api_secret=os.getenv("LIVEKIT_API_SECRET"),
        )
        .with_identity(identity)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room,
                can_publish=True,
                can_subscribe=True,
            )
        )
        .with_ttl(datetime.timedelta(minutes=ttl_minutes))
    )
    return token.to_jwt()


@app.get("/health")
def health():
    return jsonify({"ok": True})


def _issue_token(identity: str, room: str, ttl_minutes: int):
    if not os.getenv("LIVEKIT_API_KEY") or not os.getenv("LIVEKIT_API_SECRET"):
        return jsonify({"error": "LIVEKIT_API_KEY / LIVEKIT_API_SECRET missing"}), 500

    if not identity or not room:
        return jsonify({"error": "identity and room are required"}), 400

    try:
        jwt_token = generate_livekit_token(identity=identity, room=room, ttl_minutes=ttl_minutes)
        return jsonify(
            {
                "token": jwt_token,
                "livekit_url": os.getenv("LIVEKIT_URL"),
                "identity": identity,
                "room": room,
                "ttl_minutes": ttl_minutes,
            }
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.get("/token")
def token_get():
    identity = request.args.get("identity")
    room = request.args.get("room")
    ttl_minutes = int(request.args.get("ttl_minutes", 60))
    return _issue_token(identity=identity, room=room, ttl_minutes=ttl_minutes)


@app.post("/token")
def token_post():
    body = request.get_json(silent=True) or {}
    identity = body.get("identity")
    room = body.get("room")
    ttl_minutes = int(body.get("ttl_minutes", 60))
    return _issue_token(identity=identity, room=room, ttl_minutes=ttl_minutes)


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=False)
