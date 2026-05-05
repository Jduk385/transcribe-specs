"""
client.py
─────────
Cliente HTTP para publicar issues en Jira Cloud via API v3.

Uso:
    from src.jira_publisher.client import JiraClient
    client = JiraClient(url, email, token)
    result = client.create_issue(payload)
"""

import base64
import sys
import time

import requests


_MAX_RETRIES = 3
_JIRA_ISSUE_PATH = "/rest/api/3/issue"
_JIRA_SEARCH_PATH = "/rest/api/3/search/jql"


class JiraClient:
    """Cliente HTTP para Jira Cloud API v3.

    Autenticación: Basic Auth con base64(email:token) en header Authorization.
    Manejo de errores:
      - 429: retry con backoff exponencial (1s, 2s, 4s), máx 3 retries
        (4 intentos totales).
      - 401/403: SystemExit inmediato (fail-fast).
      - 400: requests.HTTPError (caller decide skip).
    """

    def __init__(self, url: str, email: str, token: str) -> None:
        """Inicializa el cliente con credenciales Jira.

        Args:
            url:   URL base de la instancia Jira
                   (ej: https://org.atlassian.net).
            email: Email del usuario Jira.
            token: API Token de Jira.
        """
        self._base_url = url.rstrip("/")
        credentials = base64.b64encode(
            f"{email}:{token}".encode()
        ).decode()
        headers = {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._session = requests.Session()
        self._session.headers.update(headers)

    def _request_with_retry(
        self, method: str, url: str, **kwargs
    ) -> requests.Response:
        """Ejecuta una request HTTP con retry exponencial en caso de 429.

        Args:
            method: Verbo HTTP (GET, POST, PUT, etc.).
            url:    URL completa del endpoint.
            **kwargs: Argumentos adicionales pasados a requests.Session.request
                      (json, params, etc.).

        Returns:
            requests.Response exitosa.

        Raises:
            SystemExit: Si la respuesta es 401 o 403.
            requests.HTTPError: Si se agotan los retries por 429 o cualquier
                                otro error HTTP.
        """
        last_response = None

        for attempt in range(_MAX_RETRIES + 1):
            response = self._session.request(method, url, **kwargs)

            if response.status_code in (401, 403):
                sys.exit(
                    f"[ERROR] Autenticación fallida "
                    f"({response.status_code}). "
                    "Verificá JIRA_EMAIL y JIRA_API_TOKEN."
                )

            if response.status_code == 429:
                last_response = response
                if attempt < _MAX_RETRIES:
                    time.sleep(2 ** attempt)
                    continue
                raise requests.HTTPError(
                    f"Rate limit (429) agotado tras "
                    f"{_MAX_RETRIES + 1} intentos.",
                    response=last_response,
                )

            response.raise_for_status()
            return response

        # Nunca alcanzado, pero satisface mypy
        raise requests.HTTPError(
            "_request_with_retry: no se pudo completar la solicitud."
        )

    def create_issue(self, payload: dict) -> dict:
        """Crea un issue en Jira y devuelve la respuesta.

        Args:
            payload: Dict con la estructura Jira API v3
                     (fields, summary, etc).

        Returns:
            Dict con la respuesta de Jira
            (contiene ``key``, ``id``, ``self``).

        Raises:
            SystemExit: Si la respuesta es 401 o 403
                        (credenciales inválidas).
            requests.HTTPError: Si la respuesta es 400
                                (payload inválido).
            requests.HTTPError: Si se agotan los 3 reintentos
                                por 429 (4 intentos totales).
        """
        url = f"{self._base_url}{_JIRA_ISSUE_PATH}"
        response = self._request_with_retry("POST", url, json=payload)
        return response.json()

    def search_by_summary(
        self, project_key: str, title: str, issuetype_id: str
    ) -> str | None:
        """Busca un issue por summary exacto y retorna su key.

        Hace GET a /rest/api/3/search/jql con JQL que filtra por proyecto,
        summary aproximado (~) y tipo de issue. Luego filtra en Python
        con comparación exacta del summary.

        Args:
            project_key:  Clave del proyecto Jira (ej: "PROA").
            title:        Summary exacto a buscar.
            issuetype_id: ID del tipo de issue (ej: "10001").

        Returns:
            La ``key`` del primer issue con summary exactamente igual a
            ``title``, o ``None`` si no hay coincidencia exacta.

        Raises:
            SystemExit: Si la respuesta es 401 o 403.
            requests.HTTPError: Si se agotan los retries por 429.
        """
        jql = (
            f'project="{project_key}" AND summary ~ "{title}" '
            f"AND issuetype={issuetype_id}"
        )
        url = f"{self._base_url}{_JIRA_SEARCH_PATH}"
        response = self._request_with_retry(
            "GET",
            url,
            params={"jql": jql, "fields": "key,summary", "maxResults": 10},
        )
        for issue in response.json().get("issues", []):
            if issue["fields"]["summary"] == title:
                return issue["key"]
        return None

    def update_issue(self, issue_key: str, payload: dict) -> None:
        """Actualiza un issue existente en Jira.

        Args:
            issue_key: Clave del issue a actualizar (ej: "PROA-42").
            payload:   Dict con los campos a actualizar
                       (ej: ``{"fields": {"description": <ADF>}}``).

        Returns:
            None (respuesta 204 No Content).

        Raises:
            SystemExit: Si la respuesta es 401 o 403.
            requests.HTTPError: Si se agotan los retries por 429.
        """
        url = f"{self._base_url}{_JIRA_ISSUE_PATH}/{issue_key}"
        self._request_with_retry("PUT", url, json=payload)
