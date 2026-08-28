class WorkflowError(RuntimeError):
    """Expected, user-actionable workflow failure."""


class ApprovalError(WorkflowError):
    """The narration script is not explicitly approved or was modified."""


class ConfigError(WorkflowError):
    """The project configuration violates a workflow invariant."""


class ProviderError(WorkflowError):
    """A remote provider request failed safely."""
