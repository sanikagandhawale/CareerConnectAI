from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from students.views import get_student

from .services import recommend_jobs


class RecommendationsAPI(APIView):
    """GET /matching/api/recommendations/  ->  JSON list for the logged-in student."""
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != "student":
            return Response({"detail": "Students only."}, status=403)
        recs, _ = recommend_jobs(get_student(request.user))
        return Response([
            {
                "job_id": r["job"].pk, "title": r["job"].title, "company": str(r["job"].company),
                "match_percent": r["percent"], "matched_skills": r["matched"], "missing_skills": r["missing"],
            }
            for r in recs
        ])