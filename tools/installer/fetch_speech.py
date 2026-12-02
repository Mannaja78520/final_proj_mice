"""Download the voice app's hearing models ahead of time (run by the installer with the venv's Python).

    python fetch_speech.py <model> [<model> ...]      prints "ok <model>" for each one it has

faster-whisper keeps them in the Hugging Face cache, so the first spoken question does not
wait for a 1.5 GB download. A model already in the cache is not downloaded again.
"""
import sys


def main(names):
    from faster_whisper import download_model
    for name in names:
        try:
            download_model(name, local_files_only=True)
        except Exception:                                  # noqa: BLE001 - not cached yet
            print("get %s" % name, flush=True)
            try:
                download_model(name)
            except Exception as e:                         # noqa: BLE001
                print("failed %s: %s" % (name, e), flush=True)
                continue
        print("ok %s" % name, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
