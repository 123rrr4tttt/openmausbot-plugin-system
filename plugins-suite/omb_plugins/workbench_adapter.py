"""Concept Architecture Workbench `EntryShape` & AST Scanner adapter for OpenMausBot Plugins.

Bridges `omb_plugins` into `concept_workbench` + `functorial_kit` outside `omb_plugins.core`,
keeping `omb_plugins.core` strictly standard-library-only with zero external repository imports:
  - `concept-workbench shapes --root . --catalog catalog.py` discovers `omb.plugin-spec.v1`
  - `concept-workbench scan --root . --catalog catalog.py --shape omb.plugin-spec.v1 ...`
    performs pure AST read-only discovery (without importing target code)
  - `concept-workbench sync / check / verify --root . --catalog catalog.py`
    mechanically generates `registries/*.json` and executes L1–L5 law witnesses.
"""
from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path, PurePosixPath
import sys
from types import FunctionType, ModuleType
from typing import Any, Callable, Tuple, Union

from omb_plugins.core.paths import ensure_workbench_paths

ensure_workbench_paths()

from concept_workbench.entry_shapes import EntryScanResult, EntryShape  # type: ignore  # noqa: E402
from concept_workbench.python_scan import ScanDiagnostic, SourceSnapshot  # type: ignore  # noqa: E402
from functorial_kit import (  # type: ignore  # noqa: E402
    BindingAccepted,
    BindingRejected,
    ContributionObject,
    ContributionVerification,
    Failure,
    NativeBindingIssue,
    NativeContribution,
    NativeContributionRule,
    ProjectedContributionSpec,
    VerificationCheck,
    compile_native_contribution,
    contribution_failures,
    define_failure_family,
    define_law_witness,
)

from omb_plugins.core.plugin_functor import (  # noqa: E402
    DerivedAgentToolset,
    PluginContributionSpec,
    PluginFailure,
    TurnContextEnvelope,
    UiSurfaceManifest,
    derive_agent_tools,
    derive_turn_context,
    derive_ui_surface_manifest,
)

OMB_PLUGIN_ENTRY_SHAPE_ID = "omb.plugin-spec.v1"

OMB_PLUGIN_FAILURES = define_failure_family(
    "omb.plugin",
    (
        "DOMAIN_REJECTION",
        "AUTHORITY_DECLINED",
        "STALENESS_CONFLICT",
        "TRANSPORT_UNAVAILABLE",
        "PLUGIN_SPEC_INVALID",
    ),
)


@dataclass(frozen=True)
class OmbPluginCandidate:
    """AST-discovered candidate factory returning a `PluginContributionSpec`."""

    source: SourceSnapshot
    module: str
    symbol: str
    lineno: int
    end_lineno: int
    signature: str
    return_annotation: str
    supported: bool
    unsupported_reasons: Tuple[str, ...]


@dataclass(frozen=True)
class OmbPluginWitness:
    """Deferred behavioral/law witness over an assembled `OmbPluginBinding`."""

    name: str
    context: Callable[[], "OmbPluginAssemblyContext"]
    check: Callable[["OmbPluginBinding"], object]
    inputs: Tuple[str, ...] = ()


@dataclass(frozen=True)
class OmbPluginSource:
    """Authored declaration linking a scanned `OmbPluginCandidate` to semantic metadata."""

    id: str
    owner: str
    candidate: OmbPluginCandidate
    spec: PluginContributionSpec
    depends_on: Tuple[str, ...] = ()
    witnesses: Tuple[OmbPluginWitness, ...] = ()


@dataclass(frozen=True)
class OmbPluginDefinition:
    id: str
    owner: str
    candidate: OmbPluginCandidate
    spec: PluginContributionSpec
    depends_on: Tuple[str, ...]
    witnesses: Tuple[OmbPluginWitness, ...]


@dataclass(frozen=True)
class OmbPluginAssemblyContext:
    spec_factory: Callable[..., PluginContributionSpec]


@dataclass(frozen=True)
class OmbPluginBinding:
    definition: OmbPluginDefinition
    spec_factory: Callable[..., PluginContributionSpec]

    def build_spec(self, **kwargs: Any) -> PluginContributionSpec:
        return self.spec_factory(**kwargs)

    def tools(self, *, read_only: bool = False, **kwargs: Any) -> DerivedAgentToolset:
        return derive_agent_tools(self.spec_factory(**kwargs), read_only=read_only)

    def turn_context(
        self,
        request: dict[str, Any],
        **kwargs: Any,
    ) -> Union[TurnContextEnvelope, PluginFailure]:
        return derive_turn_context(self.spec_factory(**kwargs), request)

    def ui_surface(self, **kwargs: Any) -> UiSurfaceManifest:
        return derive_ui_surface_manifest(self.spec_factory(**kwargs))


def _module_name(rel: PurePosixPath) -> str:
    stem = rel.with_suffix("")
    if stem.name == "__init__":
        stem = stem.parent
    return ".".join(stem.parts)


def _format_sig(fn: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> str:
    ret = f" -> {ast.unparse(fn.returns)}" if fn.returns is not None else ""
    prefix = "async def" if isinstance(fn, ast.AsyncFunctionDef) else "def"
    return f"{prefix} {fn.name}({ast.unparse(fn.args)}){ret}"


def _plugin_factory_reasons(fn: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> Tuple[str, ...]:
    reasons: list[str] = []
    if fn.name.startswith("_"):
        reasons.append("private_symbol")
    if isinstance(fn, ast.AsyncFunctionDef):
        reasons.append("async")
    if fn.decorator_list:
        reasons.append("decorated")
    positional = [*fn.args.posonlyargs, *fn.args.args]
    required_pos = len(positional) - len(fn.args.defaults)
    if required_pos != 0:
        reasons.append("requires_positional_arguments")
    if any(d is None for d in fn.args.kw_defaults):
        reasons.append("required_keyword_only")
    ret_str = ast.unparse(fn.returns) if fn.returns is not None else ""
    if "PluginContributionSpec" not in ret_str:
        reasons.append("return_not_PluginContributionSpec")
    return tuple(reasons)


def scan_omb_plugin_entries(
    root: Path,
    paths: Tuple[str, ...],
) -> Tuple[Tuple[OmbPluginCandidate, ...], Tuple[ScanDiagnostic, ...]]:
    """Pure AST read-only discovery of `PluginContributionSpec` factories without importing code."""
    resolved_root = root.resolve(strict=True)
    candidates: list[OmbPluginCandidate] = []
    diagnostics: list[ScanDiagnostic] = []

    for raw in paths:
        rel = PurePosixPath(raw)
        if rel.is_absolute() or ".." in rel.parts or rel.suffix != ".py":
            diagnostics.append(ScanDiagnostic(raw, "INVALID_PATH", "must be a relative .py path"))
            continue
        target = resolved_root.joinpath(*rel.parts).resolve(strict=True)
        raw_bytes = target.read_bytes()
        sha = hashlib.sha256(raw_bytes).hexdigest()
        snap = SourceSnapshot(str(resolved_root), rel.as_posix(), sha)
        try:
            tree = ast.parse(raw_bytes, filename=str(target))
        except SyntaxError as exc:
            diagnostics.append(ScanDiagnostic(raw, "SYNTAX_ERROR", str(exc)))
            continue

        mod = _module_name(rel)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                reasons = _plugin_factory_reasons(node)
                ret_str = ast.unparse(node.returns) if node.returns is not None else ""
                candidates.append(
                    OmbPluginCandidate(
                        source=snap,
                        module=mod,
                        symbol=node.name,
                        lineno=node.lineno,
                        end_lineno=node.end_lineno or node.lineno,
                        signature=_format_sig(node),
                        return_annotation=ret_str,
                        supported=(len(reasons) == 0),
                        unsupported_reasons=reasons,
                    )
                )
    return tuple(candidates), tuple(diagnostics)


def scan_omb_plugin_specs(root: Path, paths: Tuple[str, ...]) -> EntryScanResult:
    """Scanner callback conforming to `concept_workbench.entry_shapes.EntryScanner`."""
    candidates, diagnostics = scan_omb_plugin_entries(root, paths)
    report = {
        "format": "omb-plugin-scan.v1",
        "shape": OMB_PLUGIN_ENTRY_SHAPE_ID,
        "candidates": [asdict(c) for c in candidates],
        "diagnostics": [asdict(d) for d in diagnostics],
    }
    return EntryScanResult(report=report, exit_code=2 if diagnostics else 0)


def select_omb_plugin_entry(root: Path, relative_path: str, symbol: str) -> OmbPluginCandidate:
    """Select one verified `omb.plugin-spec.v1` factory via static AST scan (no import)."""
    candidates, diagnostics = scan_omb_plugin_entries(root, (relative_path,))
    if diagnostics:
        d = diagnostics[0]
        raise ValueError(f"cannot scan {relative_path}: {d.code}: {d.message}")
    matched = [c for c in candidates if c.symbol == symbol and c.supported]
    if len(matched) != 1:
        raise ValueError(f"expected exactly one supported {relative_path}:{symbol} plugin factory")
    return matched[0]


def _lower(source: OmbPluginSource) -> Union[OmbPluginDefinition, Failure]:
    if not isinstance(source, OmbPluginSource) or not isinstance(source.spec, PluginContributionSpec):
        return contribution_failures.fail("CONTRIBUTION_INVALID", "expected OmbPluginSource with PluginContributionSpec")
    current_cands, diags = scan_omb_plugin_entries(
        Path(source.candidate.source.root),
        (source.candidate.source.relative_path,),
    )
    if diags or source.candidate not in current_cands:
        return contribution_failures.fail(
            "CONTRIBUTION_INVALID",
            f"scanned candidate mismatch for {source.candidate.source.relative_path}:{source.candidate.symbol}",
        )
    return OmbPluginDefinition(
        id=source.id,
        owner=source.owner,
        candidate=source.candidate,
        spec=source.spec,
        depends_on=source.depends_on,
        witnesses=source.witnesses,
    )


def _project(definition: OmbPluginDefinition) -> Union[ProjectedContributionSpec, Failure]:
    spec = definition.spec
    root_obj_id = f"{definition.id}:spec"
    objs = [ContributionObject(root_obj_id, "PluginContributionSpec", definition.owner)]
    for dobj in spec.domain_objects:
        objs.append(
            ContributionObject(
                f"{definition.id}:object:{dobj}",
                "DomainObject",
                definition.owner,
                references=(root_obj_id,),
            )
        )
    ports = (
        {
            "name": "F_Tool",
            "capability_id": f"{definition.id}:agent-tools",
            "source": definition.candidate.source.relative_path,
            "symbol": definition.candidate.symbol,
            "observe_tools": [op.name for op in spec.operations if op.effect.value == "observe"],
            "mutate_tools": [op.name for op in spec.operations if op.effect.value == "mutate"],
        },
        {
            "name": "F_Context",
            "capability_id": f"{definition.id}:turn-context",
            "context_format": spec.context_format,
            "max_context_chars": spec.max_context_chars,
        },
        {
            "name": "F_UI",
            "capability_id": f"{definition.id}:ui-surface",
            "rail_id": spec.plugin_id.replace(".", "-"),
            "tabs": [t["id"] for t in spec.ui_tabs],
        },
    )
    return ProjectedContributionSpec(
        id=definition.id,
        owner=definition.owner,
        depends_on=definition.depends_on,
        failures=(OMB_PLUGIN_FAILURES,),
        objects=tuple(objs),
        ports=ports,
    )


def _verify_factory_identity(candidate: OmbPluginCandidate, fn: object) -> Tuple[str, ...]:
    if type(fn) is not FunctionType:
        return ("spec_factory must be an ordinary synchronous Python function",)
    issues: list[str] = []
    if fn.__module__ != candidate.module:
        issues.append(f"module mismatch: {fn.__module__} != {candidate.module}")
    if fn.__qualname__ != candidate.symbol:
        issues.append(f"qualname mismatch: {fn.__qualname__} != {candidate.symbol}")
    expected_file = (Path(candidate.source.root) / candidate.source.relative_path).resolve()
    if Path(fn.__code__.co_filename).resolve() != expected_file:
        issues.append("source file mismatch against AST candidate")
    if fn.__code__.co_firstlineno != candidate.lineno:
        issues.append("source line mismatch against AST candidate")
    mod = sys.modules.get(candidate.module)
    if not (type(mod) is ModuleType and mod.__dict__.get(candidate.symbol) is fn):
        issues.append("loaded module attribute is not the declared factory function")
    return tuple(issues)


def _assemble(
    definition: OmbPluginDefinition,
    context: OmbPluginAssemblyContext,
) -> Union[OmbPluginBinding, Failure]:
    if not isinstance(context, OmbPluginAssemblyContext):
        return OMB_PLUGIN_FAILURES.fail("PLUGIN_SPEC_INVALID", "expected OmbPluginAssemblyContext")
    issues = _verify_factory_identity(definition.candidate, context.spec_factory)
    if issues:
        return OMB_PLUGIN_FAILURES.fail("PLUGIN_SPEC_INVALID", "; ".join(issues))
    return OmbPluginBinding(definition=definition, spec_factory=context.spec_factory)


def _validate_binding(
    definition: OmbPluginDefinition,
    candidate_binding: object,
) -> Union[BindingAccepted[OmbPluginBinding], BindingRejected]:
    if not isinstance(candidate_binding, OmbPluginBinding):
        return BindingRejected((NativeBindingIssue("$", "expected OmbPluginBinding"),))
    if candidate_binding.definition is not definition:
        return BindingRejected((NativeBindingIssue("$.definition", "definition mismatch"),))
    issues = _verify_factory_identity(definition.candidate, candidate_binding.spec_factory)
    if issues:
        return BindingRejected(tuple(NativeBindingIssue("$.spec_factory", msg) for msg in issues))
    return BindingAccepted(candidate_binding)


def _verification(
    definition: OmbPluginDefinition,
    native: NativeContribution[OmbPluginDefinition, OmbPluginAssemblyContext, OmbPluginBinding],
) -> Union[ContributionVerification, Failure]:
    checks: list[VerificationCheck] = []
    for w in definition.witnesses:
        def _make_runner(witness: OmbPluginWitness) -> Callable[[], object]:
            def _run() -> object:
                ctx = witness.context()
                binding = native.assemble(ctx)
                if isinstance(binding, Failure):
                    return binding
                return witness.check(binding)
            return _run

        law = define_law_witness(f"{definition.id}:{w.name}", _make_runner(w))
        if isinstance(law, Failure):
            return law
        checks.append(VerificationCheck(witness=law, inputs=w.inputs))

    src_file = str((Path(definition.candidate.source.root) / definition.candidate.source.relative_path).resolve())
    return ContributionVerification(
        rule_id=OMB_PLUGIN_ENTRY_SHAPE_ID,
        inputs=(src_file, str(Path(__file__).resolve())),
        checks=tuple(checks),
        complete=False,
    )


OMB_PLUGIN_RULE = NativeContributionRule[
    OmbPluginSource,
    OmbPluginDefinition,
    OmbPluginAssemblyContext,
    OmbPluginBinding,
](
    lower=_lower,
    project=_project,
    assemble=_assemble,
    validate_binding=_validate_binding,
    verification=_verification,
)


def omb_plugin_entry_shape() -> EntryShape[
    OmbPluginSource,
    OmbPluginDefinition,
    OmbPluginAssemblyContext,
    OmbPluginBinding,
]:
    return EntryShape(
        id=OMB_PLUGIN_ENTRY_SHAPE_ID,
        owner="omb-plugins",
        description="OpenMausBot Functorial Plugin ContributionSpec factory (F_Tool + F_Context + F_UI)",
        rule=OMB_PLUGIN_RULE,
        scanner=scan_omb_plugin_specs,
    )


def compile_omb_plugin(
    source: OmbPluginSource,
) -> Union[NativeContribution[OmbPluginDefinition, OmbPluginAssemblyContext, OmbPluginBinding], Failure]:
    return compile_native_contribution(source, OMB_PLUGIN_RULE)
