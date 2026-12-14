from crucible.models import Workflow
from crucible.workflow.registry import StepsRegistry


class WorkflowEditor():
    def __init__(self):
        self._registry = StepsRegistry()
        
    def add_step(self, workflow: Workflow, key: str) -> Workflow:
        self._registry.get_step()