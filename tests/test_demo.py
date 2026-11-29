"""The demo site that the example cards run against."""

import socket
from urllib.request import urlopen

from sentinel.demo import start_demo_site


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class TestDemoSite:
    def test_it_serves_the_pages_in_the_background(self) -> None:
        port = _free_port()
        server = start_demo_site(port=port)
        assert server is not None
        try:
            with urlopen(f"http://127.0.0.1:{port}/a11y-good.html", timeout=5) as page:
                assert b"Accessible page" in page.read()
        finally:
            server.shutdown()
            server.server_close()

    def test_a_taken_port_is_reported_not_raised(self) -> None:
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            assert start_demo_site(port=taken.getsockname()[1]) is None
