"""Knowledge-point lookup used by the standalone review adapter."""

from deeptutor.learning.models import KnowledgePoint, LearningProgress


def find_knowledge_point(
    progress: LearningProgress, kp_id: str
) -> tuple[KnowledgePoint | None, str, str]:
    for module in progress.modules:
        for knowledge_point in module.knowledge_points:
            if knowledge_point.id == kp_id:
                return knowledge_point, module.id, module.name
    return None, "", ""
