import pytest
from pydantic import ValidationError

from sellerflow.config import Settings


def test_defaults_describe_a_safe_local_process(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "SELLERFLOW_ENVIRONMENT",
        "SELLERFLOW_HOST",
        "SELLERFLOW_PORT",
        "SELLERFLOW_LOG_LEVEL",
        "SELLERFLOW_OTEL_ENABLED",
        "SELLERFLOW_OTEL_EXPORTER_OTLP_ENDPOINT",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.service_name == "sellerflow-ai"
    assert settings.environment == "local"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.otel_enabled is True


def test_environment_variables_override_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SELLERFLOW_ENVIRONMENT", "production")
    monkeypatch.setenv("SELLERFLOW_PORT", "9000")
    monkeypatch.setenv("SELLERFLOW_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("SELLERFLOW_OTEL_ENABLED", "false")
    monkeypatch.setenv(
        "SELLERFLOW_OTEL_EXPORTER_OTLP_ENDPOINT", "https://collector.example/v1/traces"
    )

    settings = Settings(_env_file=None)  # type: ignore[call-arg]

    assert settings.environment == "production"
    assert settings.port == 9000
    assert settings.log_level == "WARNING"
    assert settings.otel_enabled is False
    assert str(settings.otel_exporter_otlp_endpoint) == "https://collector.example/v1/traces"


@pytest.mark.parametrize(
    ("field", "value"),
    [("port", "0"), ("port", "70000"), ("environment", "prod"), ("log_level", "TRACE")],
)
def test_invalid_configuration_fails_during_startup(
    monkeypatch: pytest.MonkeyPatch, field: str, value: str
) -> None:
    monkeypatch.setenv(f"SELLERFLOW_{field.upper()}", value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_settings_are_immutable(settings: Settings) -> None:
    with pytest.raises(ValidationError):
        settings.port = 9000  # type: ignore[misc]
