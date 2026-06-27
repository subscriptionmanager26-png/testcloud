from gmail_agent.config import Settings


def test_auto_without_key_uses_rules():
    s = Settings(llm_provider="auto", llm_api_key=None)
    assert s.use_llm is False
    assert s.llm_config() is None


def test_auto_with_key_uses_openai_defaults():
    s = Settings(llm_provider="auto", llm_api_key="sk-test")
    assert s.use_llm is True
    cfg = s.llm_config()
    assert cfg is not None
    assert cfg.base_url == "https://api.openai.com/v1"
    assert cfg.model == "gpt-4o-mini"
    assert cfg.api_key == "sk-test"


def test_ollama_needs_no_key_and_runs_locally():
    s = Settings(llm_provider="ollama", llm_api_key=None, llm_base_url=None, llm_model=None)
    assert s.use_llm is True
    cfg = s.llm_config()
    assert cfg is not None
    assert cfg.base_url == "http://localhost:11434/v1"
    assert cfg.model == "llama3.1"
    assert cfg.api_key is None


def test_none_provider_forces_rules_even_with_key():
    s = Settings(llm_provider="none", llm_api_key="sk-test")
    assert s.use_llm is False
    assert s.llm_config() is None


def test_overrides_take_precedence():
    s = Settings(llm_provider="ollama", llm_model="mistral", llm_base_url="http://host:1234/v1")
    cfg = s.llm_config()
    assert cfg.model == "mistral"
    assert cfg.base_url == "http://host:1234/v1"
