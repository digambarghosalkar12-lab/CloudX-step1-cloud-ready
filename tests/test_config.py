import json

from src import config


def test_runtime_config_round_trip(tmp_path, monkeypatch):
    target = tmp_path / "cloudx.json"
    monkeypatch.setattr(config, "CONFIG_FILE", target)
    expected = config.RuntimeConfig(
        provider="foundry",
        model="deployment-a",
        endpoint="https://example.openai.azure.com/openai/v1",
        aws_region="us-east-1",
        temperature=0.2,
        timeout_seconds=90,
    )

    config.save_runtime_config(expected)

    assert config.get_runtime_config() == expected
    assert json.loads(target.read_text())["provider"] == "foundry"
