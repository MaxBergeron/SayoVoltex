import os
from datetime import datetime


def save_score(song_folder_path, counters):
    percentage_counter = counters["percentage_counter"]
    score_path = os.path.join(song_folder_path, "scores.txt")
    score_lines = [
        "Completed: " + datetime.now().isoformat(timespec="seconds"),
        "Score: " + str(counters["point_counter"].value),
        "Accuracy: {:.1f}%".format(percentage_counter.value),
        "Perfect: " + str(percentage_counter.perfect_hits),
        "Good: " + str(percentage_counter.good_hits),
        "Ok: " + str(percentage_counter.ok_hits),
        "Miss: " + str(percentage_counter.miss_hits),
        "Max Combo: " + str(counters["combo_counter"].highest_combo),
    ]

    with open(score_path, "a", encoding="utf-8") as score_file:
        score_file.write("\n".join(score_lines) + "\n\n")


def load_recent_scores(song_folder_path):
    score_path = os.path.join(song_folder_path, "scores.txt")
    try:
        with open(score_path, "r", encoding="utf-8") as score_file:
            contents = score_file.read()
    except FileNotFoundError:
        return []

    records = []
    current_record = {}
    for line in contents.splitlines():
        if not line.strip():
            if current_record:
                records.append(current_record)
                current_record = {}
            continue

        key, separator, value = line.partition(":")
        if separator:
            current_record[key.strip()] = value.strip()

    if current_record:
        records.append(current_record)

    return list(reversed(records[-5:]))
