"""Functorial plugin construction kernel for OpenMausBot.

Implements the single-source realization functor:
    D_plugin  --F=(F_Tool, F_Context, F_UI)-->  I_OMB

Key design commitments (aligned with Concept Architecture Workbench):
1. One canonical declaration (`PluginContributionSpec`) owns domain object names,
   primitive operations, explicit effect boundaries (`observe | mutate | handoff`),
   and the closed failure family (`FailureCategory`).
2. `F_Tool` mechanically derives provider-safe tool definitions (stripping
   keywords rejected by strict function-calling engines such as Gemini Carbon
   into explicit description contracts, while keeping full server-side schema
   validation) and enforces read-only authority gates before invoking handlers.
3. `F_Context` mechanically derives bounded, SHA-256 delta-guarded turn context
   blocks (`TurnContextEnvelope`), preserving the identity law when neither target
   selection nor underlying revision hash changed.
4. `F_UI` mechanically derives the OpenMausUI `PlacesRail` surface manifest and
   read-only snapshot descriptor without creating a second mutable state store.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

PLUGIN_MANIFEST_FORMAT = "omb.plugin-manifest.v1"


class EffectKind(str, Enum):
    """Explicit execution boundary classification."""

    OBSERVE = "observe"   # Pure read-only projection; safe at every approval level
    MUTATE = "mutate"     # Authoritative state change; blocked when read_only=True
    HANDOFF = "handoff"   # Initiates or binds an Agent work entry


class FailureCategory(str, Enum):
    """Closed observable failure family for OpenMausBot plugins."""

    DOMAIN_REJECTION = "domain_rejection"
    AUTHORITY_DECLINED = "authority_declined"
    STALENESS_CONFLICT = "staleness_conflict"
    TRANSPORT_UNAVAILABLE = "transport_unavailable"


@dataclass(frozen=True)
class PluginFailure:
    """Structured observable failure; never collapsed into a bare boolean."""

    plugin_id: str
    category: FailureCategory
    code: str
    message: str
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": False,
            "plugin_id": self.plugin_id,
            "category": self.category.value,
            "code": self.code,
            "message": self.message,
            "details": dict(self.details),
        }


@dataclass(frozen=True)
class PluginResult:
    """Uniform result envelope preserving revision witness and optional plugin traits.

    `open_world` / `adopted` remain backward-compatible optional fields while new
    domain-agnostic plugins may pass `open_world=None, adopted=None` and carry
    arbitrary metadata in `traits`.
    """

    plugin_id: str
    operation: str
    effect: EffectKind
    data: Any
    revision_sha256: Optional[str] = None
    open_world: Optional[bool] = True
    adopted: Optional[bool] = False
    traits: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "ok": True,
            "plugin_id": self.plugin_id,
            "operation": self.operation,
            "effect": self.effect.value,
            "data": self.data,
        }
        if self.open_world is not None:
            out["open_world"] = self.open_world
        if self.adopted is not None:
            out["adopted"] = self.adopted
        if self.traits:
            out["traits"] = dict(self.traits)
        if self.revision_sha256 is not None:
            out["revision_sha256"] = self.revision_sha256
        return out


@dataclass(frozen=True)
class OperationSpec:
    """One primitive morphism in D_plugin."""

    name: str
    title: str
    description: str
    effect: EffectKind
    input_schema: Dict[str, Any]
    handler: Callable[[Mapping[str, Any]], Union[PluginResult, PluginFailure]]


@dataclass(frozen=True)
class TurnContextEnvelope:
    """Derived Turn Context output (F_Context)."""

    format: str
    plugin_id: str
    unchanged: bool
    revision_sha256: str
    target_key: str
    prompt_block: str
    metadata: Dict[str, Any]


@dataclass(frozen=True)
class UiSurfaceManifest:
    """Derived OpenMausUI PlacesRail & inline-card surface descriptor (F_UI)."""

    format: str
    plugin_id: str
    version: str
    rail_id: str
    title: str
    icon: str
    context_format: str
    observe_operations: Tuple[str, ...]
    mutate_operations: Tuple[str, ...]
    tabs: Tuple[Dict[str, str], ...]


@dataclass(frozen=True)
class PluginContributionSpec:
    """Single authoritative source object for an OpenMausBot functorial plugin."""

    plugin_id: str
    version: str
    title: str
    rail_icon: str
    context_format: str
    domain_objects: Tuple[str, ...]
    operations: Tuple[OperationSpec, ...]
    ui_tabs: Tuple[Dict[str, str], ...]
    context_builder: Callable[[Mapping[str, Any], int], Union[Tuple[str, str, Dict[str, Any]], PluginFailure]]
    ui_snapshot_builder: Callable[[Optional[str]], Union[Dict[str, Any], PluginFailure]]
    max_context_chars: int = 3200
    traits: Mapping[str, Any] = field(default_factory=dict)
    route_prefix: Optional[str] = None
    mcp_entrypoint: Optional[Mapping[str, Any]] = None


# Keywords rejected by strict function-declaration engines (e.g., Gemini 4 Carbon / #7578 family)
PROVIDER_HOSTILE_SCHEMA_KEYWORDS = frozenset(
    {
        "additionalProperties",
        "maxItems",
        "minItems",
        "maxLength",
        "minLength",
        "pattern",
        "$schema",
    }
)


@dataclass(frozen=True)
class ProviderSafeSchemaResult:
    provider_schema: Dict[str, Any]
    extracted_constraints: Tuple[str, ...]


def sanitize_schema_for_providers(schema: Mapping[str, Any]) -> ProviderSafeSchemaResult:
    """Strip provider-hostile JSON Schema keywords while preserving their meaning in descriptions.

    This directly addresses OpenMausBot PATCH-003 so no tool is silently dropped by
    Gemini / Antigravity / Moonshot schema parsers, while `validate_against_full_schema`
    continues to enforce the exact authored bounds on the server side.
    """
    extracted: List[str] = []

    def _walk(node: Any, path: str) -> Any:
        if isinstance(node, list):
            return [_walk(item, path) for item in node]
        if not isinstance(node, Mapping):
            return node

        out: Dict[str, Any] = {}
        local_notes: List[str] = []

        for key, value in node.items():
            if key in PROVIDER_HOSTILE_SCHEMA_KEYWORDS:
                if key == "additionalProperties" and value is False:
                    note = "strictly no unknown fields"
                else:
                    note = f"{key}={value!r}"
                local_notes.append(note)
                extracted.append(f"{path or '<root>'}:{note}")
                continue
            if key == "properties" and isinstance(value, Mapping):
                out[key] = {
                    prop_name: _walk(prop_schema, f"{path}.{prop_name}" if path else prop_name)
                    for prop_name, prop_schema in value.items()
                }
            elif key == "items":
                out[key] = _walk(value, f"{path}[]")
            else:
                out[key] = _walk(value, path)

        if local_notes:
            constraint_suffix = f"[Constraints: {', '.join(local_notes)}]"
            existing_desc = str(out.get("description") or "").strip()
            out["description"] = f"{existing_desc} {constraint_suffix}".strip()

        return out

    sanitized = _walk(copy.deepcopy(dict(schema)), "")
    sanitized["type"] = "object"
    sanitized.setdefault("properties", {})
    return ProviderSafeSchemaResult(
        provider_schema=sanitized,
        extracted_constraints=tuple(extracted),
    )


def validate_against_full_schema(
    plugin_id: str,
    full_schema: Mapping[str, Any],
    payload: Mapping[str, Any],
) -> Optional[PluginFailure]:
    """Enforce authored required fields, types, enums, maxLength, maxItems, and additionalProperties."""
    if not isinstance(payload, Mapping):
        return PluginFailure(
            plugin_id=plugin_id,
            category=FailureCategory.DOMAIN_REJECTION,
            code="invalid_payload_type",
            message="Tool arguments must be a JSON object.",
        )

    props = full_schema.get("properties") or {}
    required = full_schema.get("required") or []
    for req_key in required:
        if req_key not in payload or payload[req_key] is None:
            return PluginFailure(
                plugin_id=plugin_id,
                category=FailureCategory.DOMAIN_REJECTION,
                code="missing_required_field",
                message=f"Missing required parameter: {req_key!r}",
                details={"field": req_key},
            )

    if full_schema.get("additionalProperties") is False:
        unknown = [k for k in payload.keys() if k not in props]
        if unknown:
            return PluginFailure(
                plugin_id=plugin_id,
                category=FailureCategory.DOMAIN_REJECTION,
                code="unknown_field_rejected",
                message=f"Unknown parameter(s) rejected by strict contract: {', '.join(sorted(unknown))}",
                details={"unknown_fields": sorted(unknown)},
            )

    for key, val in payload.items():
        if val is None or key not in props:
            continue
        spec = props[key]
        expected_type = spec.get("type")
        if expected_type == "string":
            if not isinstance(val, str):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="type_mismatch",
                    message=f"Parameter {key!r} must be a string.",
                    details={"field": key},
                )
            if "minLength" in spec and len(val) < int(spec["minLength"]):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="min_length_violation",
                    message=f"Parameter {key!r} shorter than minLength {spec['minLength']}.",
                    details={"field": key, "minLength": spec["minLength"]},
                )
            if "maxLength" in spec and len(val) > int(spec["maxLength"]):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="max_length_violation",
                    message=f"Parameter {key!r} exceeds maxLength {spec['maxLength']}.",
                    details={"field": key, "maxLength": spec["maxLength"]},
                )
            if "enum" in spec and val not in spec["enum"]:
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="enum_violation",
                    message=f"Parameter {key!r} must be one of {spec['enum']!r}.",
                    details={"field": key, "allowed": list(spec["enum"])},
                )
        elif expected_type == "integer":
            if type(val) is not int:
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="type_mismatch",
                    message=f"Parameter {key!r} must be an integer.",
                    details={"field": key},
                )
        elif expected_type == "boolean":
            if not isinstance(val, bool):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="type_mismatch",
                    message=f"Parameter {key!r} must be a boolean.",
                    details={"field": key},
                )
        elif expected_type == "array":
            if not isinstance(val, list):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="type_mismatch",
                    message=f"Parameter {key!r} must be an array.",
                    details={"field": key},
                )
            if "maxItems" in spec and len(val) > int(spec["maxItems"]):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="max_items_violation",
                    message=f"Parameter {key!r} exceeds maxItems {spec['maxItems']}.",
                    details={"field": key, "maxItems": spec["maxItems"]},
                )
        elif expected_type == "object":
            if not isinstance(val, Mapping):
                return PluginFailure(
                    plugin_id=plugin_id,
                    category=FailureCategory.DOMAIN_REJECTION,
                    code="type_mismatch",
                    message=f"Parameter {key!r} must be an object.",
                    details={"field": key},
                )
    return None


class DerivedAgentToolset:
    """Executable F_Tool realization with built-in read_only gate and full-schema check."""

    def __init__(self, spec: PluginContributionSpec, *, read_only: bool = False) -> None:
        self._spec = spec
        self._read_only = read_only
        self._ops: Dict[str, OperationSpec] = {op.name: op for op in spec.operations}

    @property
    def read_only(self) -> bool:
        return self._read_only

    def list_tools(self) -> List[Dict[str, Any]]:
        tools: List[Dict[str, Any]] = []
        for op in self._spec.operations:
            sanitized = sanitize_schema_for_providers(op.input_schema)
            is_ro = op.effect == EffectKind.OBSERVE
            tools.append(
                {
                    "name": op.name,
                    "title": op.title,
                    "description": op.description,
                    "inputSchema": sanitized.provider_schema,
                    "annotations": {
                        "title": op.title,
                        "readOnlyHint": is_ro,
                        "destructiveHint": False,
                        "idempotentHint": is_ro,
                        "openWorldHint": True,
                    },
                }
            )
        return tools

    def invoke(self, tool_name: str, arguments: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
        if tool_name not in self._ops:
            return PluginFailure(
                plugin_id=self._spec.plugin_id,
                category=FailureCategory.DOMAIN_REJECTION,
                code="unknown_operation",
                message=f"Unknown tool {tool_name!r} on plugin {self._spec.plugin_id!r}.",
            ).to_dict()

        op = self._ops[tool_name]
        args = dict(arguments or {})

        if self._read_only and op.effect == EffectKind.MUTATE:
            return PluginFailure(
                plugin_id=self._spec.plugin_id,
                category=FailureCategory.AUTHORITY_DECLINED,
                code="read_only_authority_gate",
                message=(
                    f"Operation {op.name!r} has effect={op.effect.value!r} and is declined while "
                    "the host or bot approval gate is in read-only mode."
                ),
                details={"operation": op.name, "effect": op.effect.value},
            ).to_dict()

        schema_err = validate_against_full_schema(self._spec.plugin_id, op.input_schema, args)
        if schema_err is not None:
            return schema_err.to_dict()

        outcome = op.handler(args)
        return outcome.to_dict()


def derive_agent_tools(spec: PluginContributionSpec, *, read_only: bool = False) -> DerivedAgentToolset:
    """Realization component F_Tool."""
    return DerivedAgentToolset(spec, read_only=read_only)


def derive_turn_context(
    spec: PluginContributionSpec,
    context_request: Mapping[str, Any],
) -> Union[TurnContextEnvelope, PluginFailure]:
    """Realization component F_Context with SHA-256 delta idempotence (Law L1)."""
    if context_request.get("format") != spec.context_format:
        return PluginFailure(
            plugin_id=spec.plugin_id,
            category=FailureCategory.DOMAIN_REJECTION,
            code="unsupported_context_format",
            message=(
                f"Expected context format {spec.context_format!r}, "
                f"got {context_request.get('format')!r}."
            ),
        )

    built = spec.context_builder(context_request, spec.max_context_chars)
    if isinstance(built, PluginFailure):
        return built

    revision_sha256, full_block, metadata = built
    target_key = str(metadata.get("target_key") or "")
    last_seen_sha = context_request.get("last_seen_sha256")
    last_seen_target = context_request.get("last_seen_target_key")

    if (
        isinstance(last_seen_sha, str)
        and last_seen_sha == revision_sha256
        and (last_seen_target is None or str(last_seen_target) == target_key)
    ):
        compact_marker = (
            f"[Active {spec.title} Context unchanged · "
            f"target={target_key or 'root'} · sha256={revision_sha256[:12]}]"
        )
        return TurnContextEnvelope(
            format=spec.context_format,
            plugin_id=spec.plugin_id,
            unchanged=True,
            revision_sha256=revision_sha256,
            target_key=target_key,
            prompt_block=compact_marker,
            metadata=metadata,
        )

    clipped = (
        full_block
        if len(full_block) <= spec.max_context_chars
        else full_block[: spec.max_context_chars - 24].rstrip() + "\n...[truncated to budget]"
    )
    return TurnContextEnvelope(
        format=spec.context_format,
        plugin_id=spec.plugin_id,
        unchanged=False,
        revision_sha256=revision_sha256,
        target_key=target_key,
        prompt_block=clipped,
        metadata=metadata,
    )


def derive_ui_surface_manifest(spec: PluginContributionSpec) -> UiSurfaceManifest:
    """Realization component F_UI."""
    observe_ops = tuple(op.name for op in spec.operations if op.effect == EffectKind.OBSERVE)
    mutate_ops = tuple(op.name for op in spec.operations if op.effect == EffectKind.MUTATE)
    return UiSurfaceManifest(
        format="omb.plugin.ui-surface.v1",
        plugin_id=spec.plugin_id,
        version=spec.version,
        rail_id=spec.plugin_id.replace(".", "-"),
        title=spec.title,
        icon=spec.rail_icon,
        context_format=spec.context_format,
        observe_operations=observe_ops,
        mutate_operations=mutate_ops,
        tabs=spec.ui_tabs,
    )


def export_plugin_manifest(
    spec: PluginContributionSpec,
    *,
    traits: Optional[Mapping[str, Any]] = None,
    mcp_server: Optional[Mapping[str, Any]] = None,
    route_prefix: Optional[str] = None,
) -> Dict[str, Any]:
    """Mechanically derive a declarative `omb.plugin-manifest.v1` document from `spec`.

    Produces a single cross-language contract consumed by generic Python and
    TypeScript plugin hosts without hand-maintained duplicate schemas.
    """
    toolset = derive_agent_tools(spec, read_only=False)
    surface = derive_ui_surface_manifest(spec)
    handoff_ops = [op.name for op in spec.operations if op.effect == EffectKind.HANDOFF]

    resolved_route_prefix = (
        (route_prefix or spec.route_prefix or f"/api/plugins/{spec.plugin_id}").rstrip("/")
    )
    resolved_traits: Dict[str, Any] = dict(spec.traits)
    if traits:
        resolved_traits.update(dict(traits))

    mcp_section: Dict[str, Any] = {
        "server_name": spec.plugin_id.replace(".", "-"),
        "observe_operations": list(surface.observe_operations),
        "mutate_operations": list(surface.mutate_operations),
        "handoff_operations": handoff_ops,
        "tools": toolset.list_tools(),
    }
    if spec.mcp_entrypoint:
        mcp_section.update(dict(spec.mcp_entrypoint))
    if mcp_server:
        mcp_section.update(dict(mcp_server))

    manifest_body: Dict[str, Any] = {
        "format": PLUGIN_MANIFEST_FORMAT,
        "plugin_id": spec.plugin_id,
        "version": spec.version,
        "title": spec.title,
        "route_prefix": resolved_route_prefix,
        "domain_objects": list(spec.domain_objects),
        "traits": resolved_traits,
        "mcp": mcp_section,
        "context": {
            "format": spec.context_format,
            "max_context_chars": spec.max_context_chars,
            "delta_guard": "sha256",
            "traits": dict(resolved_traits),
        },
        "ui": {
            "surface_format": surface.format,
            "rail_id": surface.rail_id,
            "title": surface.title,
            "icon": surface.icon,
            "tabs": [dict(tab) for tab in surface.tabs],
            "route_prefix": resolved_route_prefix,
        },
        "daemon": {
            "route_prefix": resolved_route_prefix,
            "dynamic_port": True,
            "auth_scheme": "bearer",
            "routes": {
                "health": f"{resolved_route_prefix}/health",
                "manifest": f"{resolved_route_prefix}/manifest",
                "snapshot": f"{resolved_route_prefix}/snapshot",
                "context": f"{resolved_route_prefix}/context",
                "tools": f"{resolved_route_prefix}/tools",
                "tool_invoke": f"{resolved_route_prefix}/tools/{{tool_name}}",
                "events": f"{resolved_route_prefix}/events",
            },
        },
    }

    canonical_bytes = json.dumps(
        manifest_body,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    manifest_body["manifest_sha256"] = hashlib.sha256(canonical_bytes).hexdigest()
    return manifest_body
