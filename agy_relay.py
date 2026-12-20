"""Transport correction for agy 1.6.1. The source and scoring in the freeze stay intact."""
from driveprobe import evaluate

original = evaluate.hydrogen


def hydrogen(*args):
    thread, answer, info = original(*args)
    # agy inserts system_message metadata on resume. Keep all other step types.
    if "system_message" in info["items"]:
        info["system_message"] = True
        info["items"].remove("system_message")
    return thread, answer, info


if __name__ == "__main__":
    evaluate.hydrogen = hydrogen
    evaluate.collect("agy")
