"""Benchmark candidate voices on a mixed English + Chinese sentence (PLAN Q3 / 8.2).

Run inside the TTS container:

    docker compose exec tts python benchmark.py --providers local edge
    docker compose exec tts python benchmark.py --providers local --voices zf_xiaoxiao zf_xiaoyi
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time

from providers import TTSError

MIXED = "你好! Let's try a few words together, 然后 we will practise a little."


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--providers", nargs="+", default=["local"])
    parser.add_argument("--voices", nargs="*", default=None)
    parser.add_argument("--text", default=MIXED)
    args = parser.parse_args()

    providers = {}
    if "local" in args.providers:
        try:
            from providers import KokoroProvider

            providers["local"] = KokoroProvider()
        except Exception as e:  # noqa: BLE001
            print(f"local provider unavailable: {e}")
    if "edge" in args.providers:
        try:
            from providers import EdgeProvider

            providers["edge"] = EdgeProvider()
        except Exception as e:  # noqa: BLE001
            print(f"edge provider unavailable: {e}")

    results = []
    for name, provider in providers.items():
        print(f"loading {name}...", flush=True)
        try:
            await provider.load()
        except Exception as e:  # noqa: BLE001
            print(f"{name} failed to load: {e}")
            continue
        voices = [
            voice for voice in provider.voices if not args.voices or voice.id in args.voices
        ]
        for voice in voices:
            started = time.perf_counter()
            try:
                wav = await provider.synthesize(args.text, voice.id)
                elapsed = time.perf_counter() - started
                results.append(
                    {
                        "provider": name,
                        "voice": voice.id,
                        "language": voice.language,
                        "seconds": round(elapsed, 2),
                        "bytes": len(wav),
                        "ok": True,
                    }
                )
                print(f"{name} {voice.id}: {elapsed:.2f}s", flush=True)
            except (TTSError, Exception) as e:  # noqa: BLE001
                results.append(
                    {
                        "provider": name,
                        "voice": voice.id,
                        "language": voice.language,
                        "ok": False,
                        "error": str(e)[:200],
                    }
                )
                print(f"{name} {voice.id}: FAILED ({e})", flush=True)

    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
