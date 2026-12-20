# @arch-rel: REL-DEPLOYMENT-API-01
"""Web interface adapter backed by Supabase Storage buckets/manifests.

# @arch-id: SYS-DATA-PLATFORM.CNT-DEPLOYMENT.CMP-ADAPTERS
"""
from __future__ import annotations

from typing import Any, Mapping

from ..planner import desired_web_interface_state
from .storage import SupabaseBucketAdapter


class WebInterfaceAdapter(SupabaseBucketAdapter):
    adapter_name = "supabase_web"

    def desired_state(self, asset: Mapping[str, Any]) -> dict[str, Any]:
        return desired_web_interface_state(asset)
