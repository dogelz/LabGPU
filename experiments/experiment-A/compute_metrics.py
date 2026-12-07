"""Calculate the five coursework measures from the recorded group counts."""

import csv
from pathlib import Path


FIELDS = (
    "stories", "implementation_turns", "reviewed_stories", "first_review_passes",
    "rule_violations", "adr_conflicts", "reworked_stories",
)


def ratio(numerator, denominator, *, percentage=False):
    if numerator is None or not denominator:
        return "缺测"
    value = numerator / denominator
    return f"{value:.1%}" if percentage else f"{value:.2f}"


def count(value):
    if value is None:
        return "缺测"
    return value


def main():
    source = Path(__file__).with_name("metrics.csv")
    with source.open(encoding="utf-8-sig", newline="") as table:
        rows = list(csv.DictReader(table))

    if sorted(row["group"] for row in rows) != ["X", "Y"]:
        raise ValueError("metrics.csv must contain one row each for X and Y")

    print("组别\t平均单 Story 实现轮数\t首轮评审通过率\t规则违规次数\tADR 冲突次数\t返工 Story 数")
    for row in rows:
        values = {field: int(row[field]) if row[field].strip() else None for field in FIELDS}
        if any(value is not None and value < 0 for value in values.values()):
            raise ValueError(f"{row['group']} contains a negative count")
        for part, whole in (
            ("first_review_passes", "reviewed_stories"),
            ("reviewed_stories", "stories"),
            ("reworked_stories", "stories"),
        ):
            if values[part] is not None and values[whole] is not None and values[part] > values[whole]:
                raise ValueError(f"{row['group']}: {part} exceeds {whole}")

        summary = (
            row["group"],
            ratio(values["implementation_turns"], values["stories"]),
            ratio(values["first_review_passes"], values["reviewed_stories"], percentage=True),
            count(values["rule_violations"]), count(values["adr_conflicts"]), count(values["reworked_stories"]),
        )
        print(*summary, sep="\t")


if __name__ == "__main__":
    main()
