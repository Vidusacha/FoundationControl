import logging
import pytest
from src.logging_setup import SecretRedactorFilter

def test_secret_redactor_filter_explicit_secrets(caplog):
    filter = SecretRedactorFilter(secrets_to_redact=["MY_SECRET_TOKEN"])
    logger = logging.getLogger("test_explicit")
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    handler.addFilter(filter)
    logger.addHandler(handler)
    
    with caplog.at_level(logging.INFO):
        logger.info("Using token MY_SECRET_TOKEN for auth")
        assert "Using token [REDACTED] for auth" in caplog.text

def test_secret_redactor_filter_patterns(caplog):
    filter = SecretRedactorFilter()
    logger = logging.getLogger("test_pattern")
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    handler.addFilter(filter)
    logger.addHandler(handler)
    
    with caplog.at_level(logging.INFO):
        logger.info("api_key='abc-123'")
        logger.info("token: xyz789")
        logger.info("Bearer some-token-here")
        
        assert "api_key='[REDACTED]'" in caplog.text
        assert "token: [REDACTED]" in caplog.text
        assert "[REDACTED]" in caplog.text

def test_secret_redactor_filter_no_false_positives(caplog):
    filter = SecretRedactorFilter()
    logger = logging.getLogger("test_no_false")
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    handler.addFilter(filter)
    logger.addHandler(handler)
    
def test_secret_redactor_filter_json_format(caplog):
    filter = SecretRedactorFilter()
    logger = logging.getLogger("test_json")
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.addFilter(filter)
    logger.addHandler(handler)
    
    with caplog.at_level(logging.INFO):
        logger.info('{"api_key": "super-secret-123"}')
        assert "api_key" in caplog.text
        assert "[REDACTED]" in caplog.text
        assert "super-secret-123" not in caplog.text
        # The regex might be tricky with JSON. Let's see.
