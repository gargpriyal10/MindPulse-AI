from datetime import datetime

from flask_jwt_extended import get_jwt_identity

from app.database import db
from app.models.session import Session
from app.models.emotion_history import EmotionHistory

def start_session():
    user_id = get_jwt_identity()

    session = Session(
        user_id=user_id,
        status="active"
    )

    db.session.add(session)
    db.session.commit()

    return {
        "success": True,
        "message": "Session started successfully.",
        "session": {
            "id": session.id,
            "user_id": session.user_id,
            "status": session.status,
            "started_at": session.started_at
        }
    }, 201


def end_session(session_id):
    user_id = get_jwt_identity()

    session = Session.query.filter_by(
        id=session_id,
        user_id=user_id
    ).first()

    if not session:
        return {
            "success": False,
            "message": "Session not found."
        }, 404

    if session.status == "completed":
        return {
            "success": False,
            "message": "Session is already completed."
        }, 400

    session.ended_at = datetime.utcnow()
    session.status = "completed"

    emotion_scores = {
        "happiness": 100,
        "happy": 100,
        "neutral": 70,
        "surprise": 70,
        "sadness": 40,
        "sad": 40,
        "anger": 30,
        "fear": 30,
        "disgust": 30
    }

    emotions = EmotionHistory.query.filter_by(
        user_id=user_id,
        session_id=session.id
    ).all()

    scores = [
        emotion_scores[emotion.emotion.lower().strip()]
        for emotion in emotions
        if emotion.emotion.lower().strip() in emotion_scores
    ]

    if scores:
        session.wellbeing_score = round(
            sum(scores) / len(scores), 2
        )

    db.session.commit()

    return {
        "success": True,
        "message": "Session ended successfully.",
        "session": {
            "id": session.id,
            "user_id": session.user_id,
            "status": session.status,
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "wellbeing_score": session.wellbeing_score
        }
    }, 200

def get_user_sessions():
    user_id = get_jwt_identity()

    sessions = (
        Session.query
        .filter_by(user_id=user_id)
        .order_by(Session.started_at.desc())
        .all()
    )

    session_data = []

    for session in sessions:
        emotions = (
            EmotionHistory.query
            .filter_by(
                user_id=user_id,
                session_id=session.id
            )
            .order_by(EmotionHistory.created_at.desc())
            .all()
        )

        latest_emotion = emotions[0] if emotions else None

        session_data.append({
            "id": session.id,
            "status": session.status,
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "emotion": latest_emotion.emotion if latest_emotion else None,
            "confidence": latest_emotion.confidence if latest_emotion else None,
            "emotion_count": len(emotions),
            "wellbeing_score": session.wellbeing_score
        })

    return {
        "success": True,
        "count": len(session_data),
        "sessions": session_data
    }, 200
