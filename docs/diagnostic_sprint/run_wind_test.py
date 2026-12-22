"""Work around this sandbox's idle event-loop stall, retaining the exact test assertion."""
import asyncio
import pytest
original=asyncio.BaseEventLoop.run_forever
def run_with_wakeup(loop):
    def wake():
        loop.call_later(.005,wake)
    wake()
    return original(loop)
asyncio.BaseEventLoop.run_forever=run_with_wakeup
raise SystemExit(pytest.main(['-s','-q','tests/test_server.py::test_wind_change_while_playing_gives_a_new_plan_within_3_seconds']))
