"""Built-in remediation rules for Buttress."""

from buttress.remediation.rules.builtin.lazy_import_wrapper import LazyImportWrapperRule
from buttress.remediation.rules.builtin.module_policy_deprecation import ModulePolicyDeprecationRule
from buttress.remediation.rules.builtin.remove_stale_ignore_comment import (
    RemoveStaleIgnoreCommentRule,
)
from buttress.remediation.rules.builtin.remove_unused_forbidden_import import (
    RemoveUnusedForbiddenImportRule,
)
from buttress.remediation.rules.builtin.replace_with_public_facade import (
    ReplaceWithPublicFacadeRule,
)
from buttress.remediation.rules.builtin.type_checking_guard import WrapTypeCheckingGuardRule

__all__ = [
    "LazyImportWrapperRule",
    "ModulePolicyDeprecationRule",
    "RemoveStaleIgnoreCommentRule",
    "RemoveUnusedForbiddenImportRule",
    "ReplaceWithPublicFacadeRule",
    "WrapTypeCheckingGuardRule",
]
