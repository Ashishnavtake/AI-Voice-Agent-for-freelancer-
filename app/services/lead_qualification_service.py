from app.models.conversation import ConversationSession, LeadQualification


class LeadQualificationService:
    def extract_from_latest_user_turn(self, session: ConversationSession) -> LeadQualification:
        latest_user_text = next(
            (turn.text for turn in reversed(session.turns) if turn.speaker == "user"),
            "",
        ).strip()
        current = session.qualification

        if not latest_user_text:
            return current.model_copy(deep=True)

        extracted = current.model_copy(deep=True)

        if not extracted.requirement:
            extracted.requirement = latest_user_text
            return extracted

        if not extracted.timeline:
            extracted.timeline = latest_user_text
            return extracted

        if not extracted.budget:
            extracted.budget = latest_user_text
            return extracted

        return extracted

    def infer_interest_level(self, session: ConversationSession) -> LeadQualification:
        qualification = session.qualification.model_copy(deep=True)

        if qualification.interest_level:
            return qualification

        detail_score = sum(
            1
            for value in [
                qualification.requirement,
                qualification.budget,
                qualification.timeline,
            ]
            if value
        )

        if detail_score >= 3:
            qualification.interest_level = "Hot"
        elif detail_score == 2:
            qualification.interest_level = "Warm"
        elif detail_score == 1:
            qualification.interest_level = "Cold"

        return qualification


lead_qualification_service = LeadQualificationService()
