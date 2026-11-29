import os
import pytest

# Ensure tests run with MOCK_LLM=1 by default to prevent network calls to local Ollama
os.environ["MOCK_LLM"] = "1"
