from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

LABELS = ("legitimate", "scam")
SPLITS = ("train", "validation", "test")
N_FOLDS = 5
SEED = 42
SPLIT_METHOD = "StratifiedGroupKFold(n_splits=5); test=0, validation=1, train=2-4"


@dataclass(frozen=True)
class GroupKeys:
    campaign: str
    template: str
    duplicate: str
    raw_duplicate: str = ""


def connected_groups(
    rows: list[GroupKeys], links: Iterable[tuple[int, int]] = ()
) -> list[str]:
    parents = list(range(len(rows)))
    sizes = [1] * len(rows)

    def root(index: int) -> int:
        while index != parents[index]:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(first: int, second: int) -> None:
        left, right = root(first), root(second)
        if left == right:
            return
        if sizes[left] < sizes[right]:
            left, right = right, left
        parents[right] = left
        sizes[left] += sizes[right]

    first_seen: dict[tuple[str, str], int] = {}
    for index, row in enumerate(rows):
        for kind in ("campaign", "template", "duplicate", "raw_duplicate"):
            value = getattr(row, kind)
            if not value:
                continue
            first = first_seen.setdefault((kind, value), index)
            union(first, index)

    for first, second in links:
        union(first, second)

    group_ids: dict[int, str] = {}
    return [group_ids.setdefault(root(index), f"G{len(group_ids) + 1:06d}") for index in range(len(rows))]


def split_groups(labels: list[str], group_ids: list[str], seed: int = SEED) -> list[str]:
    from sklearn.model_selection import StratifiedGroupKFold

    if len(labels) != len(group_ids) or set(labels) != set(LABELS):
        raise ValueError("Cần hai nhãn hợp lệ và đúng một nhóm cho mỗi bản ghi.")
    label_groups = defaultdict(set)
    for label, group_id in zip(labels, group_ids, strict=True):
        label_groups[label].add(group_id)
    if min(map(len, label_groups.values())) < N_FOLDS:
        raise ValueError(f"Mỗi nhãn cần ít nhất {N_FOLDS} nhóm sau khi loại bản trùng.")

    folds = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    partitions = ["train"] * len(labels)
    for fold, (_, indices) in enumerate(folds.split(labels, labels, group_ids)):
        if fold < 2:
            for index in indices:
                partitions[index] = ("test", "validation")[fold]

    seen_splits: dict[str, str] = {}
    split_labels = defaultdict(set)
    for label, group_id, split in zip(labels, group_ids, partitions, strict=True):
        if seen_splits.setdefault(group_id, split) != split:
            raise ValueError("Một nhóm xuất hiện trong nhiều tập.")
        split_labels[split].add(label)
    if any(split_labels[split] != set(LABELS) for split in SPLITS):
        raise ValueError("Có tập thiếu lớp. Cần rà soát phân bố theo nhóm trước khi chốt.")
    return partitions
