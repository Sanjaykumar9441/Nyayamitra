from __future__ import annotations

import os

os.environ.update(
    {
        "SUPABASE_URL": "https://test-project.supabase.invalid",
        "NEXT_PUBLIC_SUPABASE_ANON_KEY": "test-public-key",
        "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key",
        "LLM_PROVIDER": "mock",
    }
)
