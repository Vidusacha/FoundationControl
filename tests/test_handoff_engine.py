import pytest
from handoff_engine import parse_model

def test_parse_model_standard():
    ref = parse_model("ollama/qwen2.5")
    assert ref["id"] == "qwen2.5"
    assert ref["providerID"] == "ollama"
    assert "variant" not in ref

def test_parse_model_with_variant():
    ref = parse_model("ollama/qwen2.5#latest")
    assert ref["id"] == "qwen2.5"
    assert ref["providerID"] == "ollama"
    assert ref["variant"] == "latest"

def test_parse_model_invalid():
    with pytest.raises(ValueError):
        parse_model("just_a_model")
    with pytest.raises(ValueError):
        parse_model("provider/")
    with pytest.raises(ValueError):
        parse_model("/model")

if __name__ == "__main__":
    pytest.main([__file__])
