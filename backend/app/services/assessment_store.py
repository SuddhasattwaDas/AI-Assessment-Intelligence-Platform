class AssessmentStore:

    def __init__(self):

        self._assessments = {}

    def create(
        self,
        assessment_id: str,
        data: dict
    ):

        self._assessments[
            assessment_id
        ] = data

    def get(
        self,
        assessment_id: str
    ):

        return self._assessments.get(
            assessment_id
        )

    def update(
        self,
        assessment_id: str,
        data: dict
    ):

        if assessment_id not in self._assessments:

            raise KeyError(
                "Assessment not found"
            )

        self._assessments[
            assessment_id
        ] = data

        return data


assessment_store = AssessmentStore()