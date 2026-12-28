import pytest

from dataset_pipeline.grouping import LABELS, SPLITS, GroupKeys, connected_groups, split_groups


def test_links_campaign_templates_and_duplicates_transitively():
    groups = connected_groups([
        GroupKeys("campaign", "", "one"),
        GroupKeys("campaign", "template", "two", "raw-key"),
        GroupKeys("", "template", "three"),
        GroupKeys("", "", "three"),
        GroupKeys("", "", "four", "raw-key"),
        GroupKeys("", "campaign", "five"),
    ])

    assert len(set(groups[:5])) == 1
    assert groups[5] != groups[0]


def test_split_is_reproducible_disjoint_and_contains_both_classes():
    # Test fold metadata only. No message text or research dataset.
    group_ids = [f"group-{index}" for index in range(10) for _ in LABELS]
    labels = list(LABELS) * 10

    splits = split_groups(labels, group_ids)

    assert splits == split_groups(labels, group_ids)
    for group in set(group_ids):
        assert len({split for candidate, split in zip(group_ids, splits) if candidate == group}) == 1
    for partition in SPLITS:
        assert {label for label, split in zip(labels, splits) if split == partition} == set(LABELS)


def test_split_requires_enough_distinct_groups_per_class():
    with pytest.raises(ValueError, match="ít nhất 5 nhóm"):
        split_groups(list(LABELS) * 5, ["same-group"] * 10)
