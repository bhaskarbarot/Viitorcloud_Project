"""
Basic test cases for the Agentic RAG system.
Run with: python -m pytest scripts/test_system.py -v
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.utils.helpers import is_exit_intent, cosine_similarity, normalize_whitespace, generate_chunk_id
from app.pipeline.cleaner import clean_text, is_boilerplate, deduplicate
from app.pipeline.chunker import split_text, chunk_document


# --- Helpers ---

def test_exit_intent_positive():
    assert is_exit_intent("bye") is True
    assert is_exit_intent("thanks a lot") is True
    assert is_exit_intent("done") is True
    assert is_exit_intent("DONE") is True


def test_exit_intent_negative():
    assert is_exit_intent("what is machine learning?") is False
    assert is_exit_intent("tell me more") is False


def test_cosine_similarity_identical():
    v = [1.0, 0.0, 0.0]
    assert cosine_similarity(v, v) == 1.0


def test_cosine_similarity_orthogonal():
    assert cosine_similarity([1, 0], [0, 1]) == 0.0


def test_normalize_whitespace():
    assert normalize_whitespace("  hello   world  ") == "hello world"


def test_generate_chunk_id():
    cid = generate_chunk_id("my_doc.pdf", 3)
    assert "3" in cid


# --- Cleaner ---

def test_clean_text():
    dirty = "Hello\x00 World   test"
    result = clean_text(dirty)
    assert "\x00" not in result
    assert "  " not in result


def test_is_boilerplate():
    assert is_boilerplate("click here to subscribe to our newsletter") is True
    assert is_boilerplate("machine learning is a subfield of AI") is False


def test_deduplicate():
    docs = [
        {"text": "Hello world this is a test document"},
        {"text": "Hello world this is a test document"},
        {"text": "Different content here"}
    ]
    result = deduplicate(docs)
    assert len(result) == 2


# --- Chunker ---

def test_split_text_basic():
    text = " ".join(["word"] * 1200)
    chunks = split_text(text, chunk_size=600, overlap=100)
    assert len(chunks) >= 2


def test_chunk_document():
    doc = {
        "text": " ".join(["word"] * 700),
        "source_type": "pdf",
        "source_name": "test.pdf"
    }
    chunks = chunk_document(doc)
    assert len(chunks) >= 1
    assert "chunk_id" in chunks[0]
    assert "source_name" in chunks[0]
    assert chunks[0]["source_name"] == "test.pdf"


# --- Conversation stopping conditions ---

def test_no_data_query():
    from app.agents.answering_agent import AnsweringAgent
    agent = AnsweringAgent()
    result = agent.answer("some question", [])
    assert "No relevant sources" in result


if __name__ == "__main__":
    tests = [
        test_exit_intent_positive,
        test_exit_intent_negative,
        test_cosine_similarity_identical,
        test_cosine_similarity_orthogonal,
        test_normalize_whitespace,
        test_generate_chunk_id,
        test_clean_text,
        test_is_boilerplate,
        test_deduplicate,
        test_split_text_basic,
        test_chunk_document,
        test_no_data_query,
    ]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {t.__name__}: {e}")
    print(f"\n{passed}/{len(tests)} tests passed")
