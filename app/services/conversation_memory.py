from datetime import datetime, timezone
from threading import Lock

from app.models.conversation import (
    ConversationSession,
    ConversationSessionSummary,
    ConversationTurn,
    LeadQualification,
)


class ConversationMemoryService:
    def __init__(self) -> None:
        self._sessions: dict[str, ConversationSession] = {}
        self._lock = Lock()

    def get_or_create_session(
        self,
        call_sid: str,
        lead_name: str,
        service: str,
        company: str | None,
    ) -> ConversationSession:
        with self._lock:
            session = self._sessions.get(call_sid)
            if session is None:
                session = ConversationSession(
                    call_sid=call_sid,
                    lead_name=lead_name,
                    service=service,
                    company=company,
                )
                self._sessions[call_sid] = session
            return session

    def get_session(self, call_sid: str) -> ConversationSession | None:
        with self._lock:
            return self._sessions.get(call_sid)

    def list_sessions(self) -> list[ConversationSessionSummary]:
        with self._lock:
            sessions = [
                ConversationSessionSummary(
                    call_sid=session.call_sid,
                    lead_name=session.lead_name,
                    service=session.service,
                    company=session.company,
                    call_status=session.call_status,
                    is_completed=session.is_completed,
                    no_speech_count=session.no_speech_count,
                    last_user_transcript=session.last_user_transcript,
                    last_assistant_reply=session.last_assistant_reply,
                    human_takeover_requested=session.human_takeover_requested,
                    transfer_target=session.transfer_target,
                    browser_client_identity=session.browser_client_identity,
                    qualification=session.qualification,
                    updated_at=session.updated_at,
                )
                for session in self._sessions.values()
            ]
        return sorted(sessions, key=lambda item: item.updated_at, reverse=True)

    def add_turn(self, call_sid: str, speaker: str, text: str) -> ConversationSession:
        with self._lock:
            session = self._sessions[call_sid]
            session.turns.append(ConversationTurn(speaker=speaker, text=text))
            session.updated_at = datetime.now(timezone.utc)
            if speaker == "user":
                session.last_user_transcript = text
                session.no_speech_count = 0
            if speaker == "assistant":
                session.last_assistant_reply = text
            return session

    def update_qualification(
        self,
        call_sid: str,
        qualification: LeadQualification,
        is_completed: bool = False,
    ) -> ConversationSession:
        with self._lock:
            session = self._sessions[call_sid]
            current = session.qualification
            session.qualification = LeadQualification(
                requirement=qualification.requirement or current.requirement,
                budget=qualification.budget or current.budget,
                timeline=qualification.timeline or current.timeline,
                interest_level=qualification.interest_level or current.interest_level,
            )
            if is_completed:
                session.is_completed = True
            session.updated_at = datetime.now(timezone.utc)
            return session

    def mark_human_takeover(
        self,
        call_sid: str,
        transfer_target: str,
        browser_client_identity: str | None = None,
    ) -> ConversationSession | None:
        with self._lock:
            session = self._sessions.get(call_sid)
            if not session:
                return None
            session.human_takeover_requested = True
            session.transfer_target = transfer_target
            session.browser_client_identity = browser_client_identity
            session.call_status = "transferring"
            session.updated_at = datetime.now(timezone.utc)
            return session

    def increment_no_speech(self, call_sid: str) -> ConversationSession:
        with self._lock:
            session = self._sessions[call_sid]
            session.no_speech_count += 1
            session.updated_at = datetime.now(timezone.utc)
            return session

    def update_call_status(self, call_sid: str, call_status: str) -> ConversationSession | None:
        with self._lock:
            session = self._sessions.get(call_sid)
            if not session:
                return None
            session.call_status = call_status
            if call_status in {"completed", "canceled", "busy", "failed", "no-answer"}:
                session.is_completed = True
            session.updated_at = datetime.now(timezone.utc)
            return session


conversation_memory_service = ConversationMemoryService()
