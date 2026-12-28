from dataset_pipeline.grouping import GroupKeys, connected_groups
from dataset_pipeline.public_sms import RESIDUAL, mask_public_text, similar_pairs, template_key


def test_public_mask_handles_defanged_network_and_identifier_tokens():
    text = "hxxps : / / example[.]org OTP: A1B2C3 １２３ OTP: 1 2 3 4 5 6"

    masked = mask_public_text(text)

    assert "example" not in masked
    assert "A1B2C3" not in masked
    assert "[URL]" in masked
    assert "[CODE]" in masked
    assert not RESIDUAL.search(masked)
    assert mask_public_text(masked) == masked


def test_near_links_create_transitive_groups():
    first = "aabbccddeeffgghhiijjkkllmmnnooppqqrrss"
    second = first + "t"
    third = "zyxwvutsrqponmlkjihgfedcba"
    templates = [template_key(value) for value in (first, second, third)]

    assert similar_pairs(templates) == [(0, 1)]
    groups = connected_groups(
        [GroupKeys("", "", str(index)) for index in range(3)],
        similar_pairs(templates),
    )
    assert groups[0] == groups[1]
    assert groups[2] != groups[0]
