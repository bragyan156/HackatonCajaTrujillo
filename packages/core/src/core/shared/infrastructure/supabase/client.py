from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SupabaseApiConfig:
    """Connection details for the Supabase REST surface (service role, server side only)."""

    url: str
    public_url: str
    service_role_key: str
    bucket: str

    def service_headers(self) -> dict[str, str]:
        return {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
        }
