from app.storage.history_store import HistoryStore


def main():

    history = HistoryStore()

    history.save_snapshot({

        "commits": 6,

        "merged_prs": 1,

        "engineering_score": 61

    })

    print("Latest Snapshot")

    print(
        history.load_latest()
    )


if __name__ == "__main__":

    main()