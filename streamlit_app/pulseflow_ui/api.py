"""HTTP client for the PulseFlow API. No Streamlit imports: easy to test."""

from __future__ import annotations

from typing import Any

import httpx

from pulseflow_ui.errors import describe_error


class ApiError(Exception):
    """An API call failed. ``message`` is already in Arabic, ready to show."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class PulseFlowAPI:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        *,
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout
        self._transport = transport

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: Any = None,
        data: dict[str, str] | None = None,
        auth: bool = True,
    ) -> Any:
        headers = {"Accept": "application/json"}

        if auth and self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        clean_params = {
            key: value
            for key, value in (params or {}).items()
            if value is not None and value != ""
        }

        try:
            with httpx.Client(
                timeout=self._timeout, transport=self._transport
            ) as client:
                response = client.request(
                    method,
                    f"{self._base_url}{path}",
                    params=clean_params or None,
                    json=json,
                    data=data,
                    headers=headers,
                )
        except httpx.HTTPError:
            raise ApiError(0, describe_error(0, None)) from None

        if response.is_error:
            detail = None

            try:
                detail = response.json().get("detail")
            except (ValueError, AttributeError):
                pass

            raise ApiError(
                response.status_code,
                describe_error(response.status_code, detail),
            )

        if response.status_code == 204:
            return None

        return response.json()

    # --- session -----------------------------------------------------------

    def login(self, email: str, password: str) -> str:
        result = self._request(
            "POST",
            "/auth/token",
            data={"username": email, "password": password},
            auth=False,
        )

        return result["access_token"]

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/users/me")

    def my_roles(self) -> list[str]:
        return self._request("GET", "/users/me/roles")["roles"]

    # --- tickets -----------------------------------------------------------

    def list_tickets(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/tickets",
            params={
                "status": status,
                "priority": priority,
                "search": search.strip() if search else None,
                "offset": offset,
                "limit": limit,
            },
        )

    def get_ticket(self, ticket_id: str) -> dict[str, Any]:
        return self._request("GET", f"/tickets/{ticket_id}")

    def create_ticket(
        self, description: str, location_id: str | None
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/tickets",
            json={"description": description, "location_id": location_id},
        )

    def update_status(self, ticket_id: str, status: str) -> dict[str, Any]:
        return self._request(
            "PATCH", f"/tickets/{ticket_id}/status", json={"status": status}
        )

    def assign_department(self, ticket_id: str, department_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/tickets/{ticket_id}/assignments",
            json={"department_id": department_id},
        )

    def list_events(self, ticket_id: str) -> list[dict[str, Any]]:
        return self._request(
            "GET", f"/tickets/{ticket_id}/events", params={"limit": 100}
        )

    # --- reference data ----------------------------------------------------

    def list_departments(self) -> list[dict[str, Any]]:
        return self._request("GET", "/departments")

    def list_locations(self) -> list[dict[str, Any]]:
        return self._request("GET", "/locations", params={"limit": 100})

    def list_categories(self) -> list[dict[str, Any]]:
        return self._request("GET", "/categories", params={"limit": 100})

    # --- AI analysis and review ---------------------------------------------

    def get_analysis(self, ticket_id: str) -> dict[str, Any] | None:
        """Latest AI analysis of a ticket, or None if there is none yet."""

        try:
            return self._request("GET", f"/tickets/{ticket_id}/analysis")
        except ApiError as exc:
            if exc.status == 404:
                return None

            raise

    def request_analysis(self, ticket_id: str) -> None:
        self._request("POST", f"/tickets/{ticket_id}/analysis")

    def pending_analyses(
        self, *, offset: int = 0, limit: int = 5
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET", "/analyses/pending", params={"offset": offset, "limit": limit}
        )

    def review_analysis(
        self,
        analysis_id: str,
        decision: str,
        *,
        corrected_category_id: str | None = None,
        corrected_priority: str | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"decision": decision}

        if corrected_category_id:
            body["corrected_category_id"] = corrected_category_id

        if corrected_priority:
            body["corrected_priority"] = corrected_priority

        if notes and notes.strip():
            body["review_notes"] = notes.strip()

        return self._request("POST", f"/analyses/{analysis_id}/review", json=body)