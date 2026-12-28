from dataset_pipeline.privacy import duplicate_key, has_text_signal, redact


def test_redacts_reserved_network_identifiers_as_literal_text():
    assert redact("https://example.org") == "[URL]"
    assert redact("name@example.org") == "[EMAIL]"
    assert redact("192.0.2.1") == "[URL]"


def test_normalizes_unicode_without_removing_vietnamese_diacritics():
    decomposed = "a\u0301"
    assert redact(decomposed) == "á"
    assert duplicate_key(" Á \u200b") == duplicate_key(decomposed)


def test_protects_formula_prefix_and_recognizes_placeholder_only_input():
    assert redact("=1+1") == "'=1+1"
    assert not has_text_signal("[URL] [TEN] 012")
    assert has_text_signal("á")
