# @arch-rel: REL-DEPLOYMENT-API-01
"""Read-only agent tool contract adapter backed by Supabase Storage.

# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ADAPTERS
"""
from __future__ import annotations

from typing import Any, Mapping

from ..planner import desired_agent_tool_state
from .storage import SupabaseBucketAdapter


class AgentToolAdapter(SupabaseBucketAdapter):
    adapter_name = "supabase_agent_tool"

    def desired_state(self, asset: Mapping[str, Any]) -> dict[str, Any]:
        return desired_agent_tool_state(asset)
