import run_collector
import httpx


"298f8f22-19a3-4cc6-a48a-071bc3618572"

url = "https://team3project21.fse-cslab.nl"

path = run_collector.root / "results" / "298f8f22-19a3-4cc6-a48a-071bc3618572" / "DungeonEscape" / "training_data.csv"


def main():
    with httpx.Client(base_url = url, timeout = 15) as client:
        run_collector.send_results(client, "298f8f22-19a3-4cc6-a48a-071bc3618572",path)


if __name__ == "__main__":
    main()
