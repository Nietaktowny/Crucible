import logging
from collections.abc import Callable
from datetime import UTC, datetime

from crucible.models import (
    FrameContext,
    StepExecutionContext,
    StepStatus,
    WorkflowErrorContext,
    WorkflowExecutionPlan,
    WorkflowRunResult,
    WorkflowStatus,
)

logger = logging.getLogger(__name__)

class WorkflowExecutor:
    """Workflow execution engine. It's a class that should
    iterate over compiled execution plan and collect results.
    It also is responsible for calling runtime guards.
    
    Responsibilities:
    
    - Running steps and passing steps results between them
    - Preparing run statistics and context information
    - Calling runtime guards defined in steps
    - Returning WorkflowRunResult
    """
     
    def run(
        self,
        workflow_execution_plan: WorkflowExecutionPlan,
        *,
        context: StepExecutionContext | None = None,
        preview_mode: bool = False,
        on_frame: Callable | None = None,
    ) -> WorkflowRunResult:
        """Run the workflow based on workflow execution plan.

        Args:
            workflow_execution_plan (WorkflowExecutionPlan): Compiled workflow execution plan to run.

        Returns:
            WorkflowRunResult: Result of the run packed together with runtime statistics and context.
        """
        result = WorkflowRunResult(name=workflow_execution_plan.workflow.name, status=WorkflowStatus.RUNNING)
        data: FrameContext | None = None
        context = context or StepExecutionContext()
        result.statistics.started_at = datetime.now(UTC)
        logger.debug(f"Applied optimizations: {workflow_execution_plan.applied_optimizations}")
        for step_execution_plan in workflow_execution_plan.steps_execution_plan:
            step = step_execution_plan.step
            if preview_mode and step.key in {"write_csv", "write_excel", "__inspect_frame"}:
                continue
            input_data = data
            try:
                logger.info(f"Executing step: {step.name}")
                for guard in step.guards():
                    guard.check(data)
                data = step.execute(data=data, context=context)
                if preview_mode:
                    data.df.collect_schema()
                if on_frame is not None:
                    on_frame(step_execution_plan.config, input_data, data)
                step_execution_plan.status = StepStatus.SUCCESS
            except Exception as e:
                step_execution_plan.status = StepStatus.FAILED
                logger.error(f"Step '{step.key}' with name '{step.name}' failed with error: {e}")
                result.error = WorkflowErrorContext(
                    error=e,
                    step_id=step_execution_plan.config.step_id,
                    step_name=step.name,
                    frame_schema=_safe_schema(input_data)
                )
                result.status = WorkflowStatus.FAILED
                break
            else:
                result.status = WorkflowStatus.SUCCESS
        result.statistics.ended_at = datetime.now(UTC)
        result.statistics.total_time = (result.statistics.ended_at - result.statistics.started_at).total_seconds()
        result.statistics.total_steps = len(workflow_execution_plan.steps_execution_plan)
        result.statistics.system_steps = len([step_plan.step.key for step_plan in workflow_execution_plan.steps_execution_plan if step_plan.step.key.startswith("__")])
        if data is not None:
            result.preview = data.preview.to_dicts() if data.preview is not None else None
            result.row_count = data.row_count
        return result
        
        


def _safe_schema(data: FrameContext | None) -> dict[str, str] | None:
    try:
        return data.schema if data is not None else None
    except Exception:
        return None
