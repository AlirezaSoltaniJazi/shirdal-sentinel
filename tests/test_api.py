"""API cards: requests, checks on their answers and values kept between steps."""

import gzip
import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import pytest

from sentinel.cards import load_card, save_card
from sentinel.check import check_card
from sentinel.compiler.api_rules import build_api_step, request_line
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.demo_api import ACCOUNT, RECORDS, Shop
from sentinel.describe import describe_compiled, step_state
from sentinel.engine import api
from sentinel.tokens import names_secret, secret_values
from sentinel.engine.api import (
    ABSENT,
    ApiSession,
    as_text,
    differences,
    execute_api,
    full_url,
    place_problem,
    read_place,
    schema_problem,
    status_matches,
    status_problem,
    walk,
)
from sentinel.engine.runner import FREE_NEEDS_BROWSER, NO_BROWSER, CardRunner
from sentinel.engine.runner import RunOptions
from sentinel.models import (
    Card,
    CardKind,
    CompiledAction,
    CompiledAnswer,
    CompiledRequest,
    Match,
    Step,
    StepType,
    Verb,
)
from sentinel.platforms import Platform
from sentinel.results import CardResult, Status
from sentinel.secrets import MASK
from sentinel.ui.components.api_step import (
    OWN,
    body_text,
    format_pairs,
    parse_body,
    parse_pairs,
    parse_schema,
    platform_choices,
    set_answer_check,
    set_option,
    set_platform,
    written_request,
)
from sentinel.ui.components.exchange import (
    exchange_title,
    header_lines,
    pretty,
    size_text,
)
from sentinel.ui.components.step_options import (
    READY_ACTIONS,
    ready_action_of,
    use_ready_action,
)

ROOT = Path(__file__).resolve().parents[1]
LOGIN = {"email": ACCOUNT["email"], "password": ACCOUNT["password"]}
RECORD = {
    "type": "object",
    "required": ["id", "title"],
    "properties": {"id": {"type": "integer"}, "title": {"type": "string"}},
}
BEARER = {"Authorization": "Bearer {{token}}"}


def _request(text: str, **options: Any) -> Step:
    return Step(type=StepType.REQUEST, text=text, options=options)


def _check(what: str, **options: Any) -> Step:
    return Step(type=StepType.ASSERT, options={"check": what, **options})


def _sign_in() -> Step:
    return _request("POST /api/login", body=LOGIN, save={"token": "body.token"})


def _run(
    card: Card, settings: Settings, options: RunOptions | None = None
) -> CardResult:
    """Run a card with no browser at all."""
    runner = CardRunner(None, Compiler(settings, None), options or RunOptions())
    return runner.run(card)


def _orders(site_url: str, *steps: Step, **fields: Any) -> Card:
    return Card(
        id="orders",
        name="Orders",
        platform=Platform.API,
        start_url=site_url,
        steps=list(steps),
        **fields,
    )


class _Odd(BaseHTTPRequestHandler):
    """A server that redirects, answers slowly and sends something that is no text."""

    def do_GET(self) -> None:  # pylint: disable=invalid-name
        """Answer by the path."""
        if self.path == "/old":
            self.send_response(302)
            self.send_header("Location", "/new")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path.startswith("/away?to="):
            self.send_response(302)
            self.send_header("Location", unquote(self.path.partition("=")[2]))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if self.path in ("/seen", "/packed"):
            packed = self.path == "/packed"
            said = dict(self.headers.items())
            # Sixty megabytes of nothing, which pack into a few thousand bytes.
            body = (
                gzip.compress(b"0" * 60_000_000)
                if packed
                else json.dumps(said).encode()
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            if packed:
                self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/slow":
            threading.Event().wait(1.5)
        body = b"\x89PNG\x00\x01" if self.path == "/picture" else b"moved here"
        kind = "image/png" if self.path == "/picture" else "text/plain"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(
        self, format: str, *args: Any
    ) -> None:  # pylint: disable=redefined-builtin
        """Keep test output clean."""


@pytest.fixture(scope="module")
def odd_url() -> Iterator[str]:
    """The address of the odd server."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Odd)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


class TestAddresses:
    def test_a_path_is_added_to_the_cards_start_url(self) -> None:
        assert full_url("/orders", "https://shop.example/v1/") == (
            "https://shop.example/v1/orders"
        )
        assert full_url("https://other.example/x", "https://shop.example") == (
            "https://other.example/x"
        )
        assert full_url("/orders") == "/orders"  # no start URL: sending says why

    def test_query_values_replace_the_ones_written_in_the_address(self) -> None:
        assert full_url(
            "https://a.example/r?genre=Pop&q=box", "", {"genre": "Jazz"}
        ) == ("https://a.example/r?q=box&genre=Jazz")

    def test_a_filled_in_value_can_hold_a_space(self) -> None:
        assert full_url("https://a.example/r?q=Box of Rain") == (
            "https://a.example/r?q=Box%20of%20Rain"
        )
        assert full_url("https://a.example/r?q=a%20b") == "https://a.example/r?q=a%20b"


class TestStatuses:
    def test_a_number_a_group_or_several(self) -> None:
        assert status_matches(200, "200") and not status_matches(201, "200")
        assert status_matches(204, "2xx") and not status_matches(301, "2xx")
        assert status_matches(404, "200, 404") and status_matches(404, "200 or 404")
        assert status_matches(500, "any") and not status_matches(200, "")

    def test_what_is_not_a_status_is_refused(self) -> None:
        assert status_problem("201") == "" and status_problem("2xx, 404") == ""
        assert "'ok' is not a status" in status_problem("ok")
        assert status_problem("2000") and status_problem("")


class TestPlaces:
    DATA = {
        "user": {"name": "Ada", "admin": False, "note": None},
        "items": [{"id": 7, "price": 9.5}, {"id": 8}],
        "odd.key": "found",
    }

    def test_a_field_is_found_by_its_place(self) -> None:
        assert walk(self.DATA, "user.name") == "Ada"
        assert walk(self.DATA, "items[0].id") == 7
        assert walk(self.DATA, "items.1.id") == 8
        assert walk(self.DATA, "items[-1].id") == 8
        assert walk(self.DATA, "items.length") == 2
        assert walk(self.DATA, "user.name.length") == 3  # the letters of a text
        assert walk({"length": 9}, "length") == 9  # a field called length is itself
        assert walk(self.DATA, '["odd.key"]') == "found"
        assert walk(self.DATA, "user.note") is None  # there, and empty

    def test_a_place_that_is_not_there(self) -> None:
        for place in ("user.age", "items[2]", "items.name", "user.name.first"):
            assert walk(self.DATA, place) is ABSENT, place

    def test_values_are_compared_as_json_writes_them(self) -> None:
        assert [as_text(value) for value in ("a", True, None, 5, 9.5)] == [
            "a",
            "true",
            "null",
            "5",
            "9.5",
        ]
        assert as_text({"id": 1}) == '{"id": 1}'

    def test_places_in_an_answer(self, site_url: str) -> None:
        session = ApiSession()
        assert read_place(session, "status") == (None, "no request was sent yet")
        session.send(
            CompiledRequest(method="POST", url="/api/login", body=LOGIN), 5000, site_url
        )
        assert read_place(session, "status") == ("200", "")
        assert read_place(session, "body.user.name") == ("Ada Lovelace", "")
        assert read_place(session, "header.content-type")[0] == (
            "application/json; charset=utf-8"
        )
        token = read_place(session, "body.token")[0]
        assert token and read_place(session, "cookie.shop_session") == (token, "")
        assert read_place(session, "url") == (f"{site_url}/api/login", "")
        assert read_place(session, "size") == (str(len(session.last.body)), "")  # type: ignore[union-attr]
        assert int(read_place(session, "time")[0] or -1) >= 0
        assert read_place(session, "body")[0].startswith('{"token"')  # type: ignore[union-attr]
        assert read_place(session, "body.user.age") == (
            None,
            "the body of the answer has no field 'user.age'",
        )
        assert read_place(session, "header.X-None") == (
            None,
            "the answer has no header 'X-None'",
        )
        assert "is not a place" in read_place(session, "headers")[1]

    def test_a_place_is_checked_before_a_run(self) -> None:
        for place in ("status", "size", "body", "body[0].id", "header.Location"):
            assert place_problem(place) == "", place
        for place in ("token", "header", "cookie", "bodyguard"):
            assert "is not a place in an answer" in place_problem(place), place


class TestSecretsInAnswers:
    def test_a_field_is_a_secret_by_its_name_and_its_value(self) -> None:
        assert names_secret("password", "abc") and names_secret("newPassword", "abc")
        assert names_secret("user_pass", "abc") and not names_secret("compass", "north")
        assert names_secret("access_token", "0123456789abcdef")
        assert not names_secret("token_type", "Bearer")
        assert not names_secret("name", "0123456789abcdef0123")
        assert not names_secret("token", 5)

    def test_they_are_found_wherever_they_are(self) -> None:
        text = (
            '{"token_type": "Bearer", "data": [{"apiKey": "k-0123456789abcdef"}], '
            '"user": {"password": "pw1"}}'
        )
        assert secret_values(text) == ["k-0123456789abcdef", "pw1"]
        assert secret_values("not json") == []


class TestRules:
    def test_a_request_is_read_from_the_steps_text(self) -> None:
        assert request_line("post /api/login") == ("POST", "/api/login")
        assert request_line("sign in") is None
        compiled = build_api_step(_request("GET {{api}}/records?genre=Jazz"))
        assert isinstance(compiled, CompiledRequest)
        assert (compiled.method, compiled.url) == ("GET", "{{api}}/records?genre=Jazz")

    def test_the_options_say_the_rest_and_win_over_the_text(self) -> None:
        step = _request(
            "GET /somewhere",
            method="put",
            url="/api/orders/1",
            status=200,
            headers={"X-Count": 5, "X-Fast": True},
            body={"quantity": 2},
            save={"order": "body.id"},
        )
        compiled = build_api_step(step)
        assert isinstance(compiled, CompiledRequest)
        assert (compiled.method, compiled.url) == ("PUT", "/api/orders/1")
        # YAML reads 200, 5 and true as a number and a yes: here they are text.
        assert compiled.status == "200"
        assert compiled.headers == {"X-Count": "5", "X-Fast": "true"}
        assert compiled.body == {"quantity": 2} and compiled.save == {
            "order": "body.id"
        }

    def test_a_request_that_cannot_be_sent_says_why(self) -> None:
        for step, problem in (
            (_request("send it"), "A request needs an address"),
            (_request("GET /x", status="ok"), "'ok' is not a status"),
            (_request("GET /x", save={"a": "nowhere"}), "is not a place in an answer"),
            (_request("GET /x", save={"my token": "body.a"}), "letters, digits and _"),
            (_request("GET /x", method="FETCH"), "unknown method"),
            (_request("GET /x", body="a", form={"b": "c"}), "not both"),
        ):
            with pytest.raises(ValueError, match=problem):
                build_api_step(step)

    def test_a_check_compares_the_way_its_part_is_usually_compared(self) -> None:
        def match_of(what: str, **options: Any) -> Match:
            compiled = build_api_step(_check(what, **{"expected": "5", **options}))
            assert isinstance(compiled, CompiledAnswer)
            return compiled.match

        assert match_of("status", expected=200) is Match.EQUALS
        assert match_of("time") is Match.AT_MOST
        assert match_of("size") is Match.AT_MOST
        assert match_of("header", name="Content-Type") is Match.CONTAINS
        assert match_of("body") is Match.CONTAINS
        assert match_of("body", name="count") is Match.EQUALS
        assert match_of("body", name="count", match="at_least") is Match.AT_LEAST

    def test_a_check_can_ask_only_that_something_is_there(self) -> None:
        there = build_api_step(_check("body", name="user"))
        assert isinstance(there, CompiledAnswer) and there.expected is None
        assert isinstance(build_api_step(_check("header", name="ETag")), CompiledAnswer)
        yes = build_api_step(_check("body", name="user.admin", expected=True))
        assert isinstance(yes, CompiledAnswer) and yes.expected == "true"

    def test_a_check_that_cannot_run_says_why(self) -> None:
        for step, problem in (
            (_check("status"), "needs an expected value"),
            (_check("body"), "needs an expected value"),
            (_check("header"), "needs the header's name"),
            (_check("time", expected="fast"), "number of milliseconds"),
            (_check("size", expected="small"), "number of bytes"),
            (_check("schema"), "needs a schema: the schema must be a mapping"),
            (_check("schema", schema={"type": "record"}), "is not a JSON Schema"),
            (_check("status", expected="fine"), "is not a status"),
            (Step(type=StepType.ASSERT, text="it works"), "says what it looks at"),
            (Step(type=StepType.NAVIGATE, text="open the shop"), "works in a browser"),
        ):
            with pytest.raises(ValueError, match=problem):
                build_api_step(step)

    def test_a_check_on_the_shape_carries_its_schema(self) -> None:
        compiled = build_api_step(_check("schema", name="records[0]", schema=RECORD))
        assert isinstance(compiled, CompiledAnswer)
        assert compiled.json_schema == RECORD and compiled.expected is None
        assert compiled.name == "records[0]"
        assert schema_problem(RECORD) == "" and schema_problem(True) == ""
        assert schema_problem("a record") == (
            "the schema must be a mapping, as a JSON Schema is"
        )

    def test_a_wait_is_the_one_action_on_the_api(self) -> None:
        wait = Step(type=StepType.ACTION, options={"verb": "wait", "value": 2})
        assert build_api_step(wait) == CompiledAction(verb=Verb.WAIT, value="2")
        with pytest.raises(ValueError, match="works in a browser"):
            build_api_step(Step(type=StepType.ACTION, text="click Buy"))

    def test_no_step_on_the_api_waits_for_claude(self) -> None:
        for step in (_request("GET /x"), _check("status", expected=200)):
            assert not step.needs_ai() and step_state(step) == "rule"


class TestTheDemoShop:
    def test_signing_in(self) -> None:
        shop = Shop()
        wrong = shop.answer(
            "POST", "/api/login", {}, {}, b'{"email": "a", "password": "b"}'
        )
        assert (wrong.status, wrong.data) == (401, {"error": "Wrong email or password"})
        right = shop.answer("POST", "/api/login", {}, {}, as_text(LOGIN).encode())
        assert right.status == 200 and right.data["user"]["name"] == "Ada Lovelace"
        token = right.data["token"]
        assert f"shop_session={token}" in right.headers["Set-Cookie"]
        for headers in (
            {"Authorization": f"Bearer {token}"},
            {"Cookie": f"other=1; shop_session={token}"},
        ):
            assert shop.answer("GET", "/api/me", {}, headers).status == 200
        assert shop.answer("GET", "/api/me", {}, {}).status == 401
        assert (
            shop.answer("GET", "/api/me", {}, {"Authorization": "Bearer x"}).status
            == 401
        )

    def test_records_are_open_to_everyone(self) -> None:
        shop = Shop()
        jazz = shop.answer("GET", "/api/records", {"genre": "jazz"}, {}).data
        assert jazz["count"] == 3 and jazz["records"][0]["title"] == "The Black Box"
        assert shop.answer("GET", "/api/records", {"q": "box"}, {}).data["count"] == 7
        assert shop.answer("GET", "/api/records/8", {}, {}).data == RECORDS[7]
        assert shop.answer("GET", "/api/records/99", {}, {}).status == 404

    def test_orders_need_a_sign_in_and_a_record_in_stock(self) -> None:
        shop = Shop()
        token = shop.answer("POST", "/api/login", {}, {}, as_text(LOGIN).encode()).data
        auth = {"Authorization": f"Bearer {token['token']}"}

        def place(body: str, headers: dict[str, str] = auth) -> Any:
            return shop.answer("POST", "/api/orders", {}, headers, body.encode())

        assert place('{"record_id": 2}', {}).status == 401
        assert place('{"record_id": 99}').status == 400
        assert place('{"record_id": 2, "quantity": 0}').status == 400
        assert place('{"record_id": 3}').status == 409  # not in stock
        assert place("not json").status == 400
        placed = place('{"record_id": 2, "quantity": 3}')
        assert placed.status == 201 and placed.headers["Location"] == "/api/orders/1"
        assert placed.data["record"] == "The Black Box"
        assert shop.answer("GET", "/api/orders", {}, auth).data == {
            "orders": [placed.data]
        }
        assert shop.answer("GET", "/api/orders/1", {}, auth).data == placed.data
        assert shop.answer("DELETE", "/api/orders/1", {}, auth).status == 204
        assert shop.answer("GET", "/api/orders/1", {}, auth).status == 404

    def test_what_is_not_there(self) -> None:
        shop = Shop()
        assert shop.answer("GET", "/api/nothing", {}, {}).status == 404
        assert shop.answer("DELETE", "/api/records", {}, {}).status == 405


class TestSending:
    def test_cookies_are_kept_between_the_requests_of_a_session(
        self, site_url: str
    ) -> None:
        session = ApiSession()
        me = CompiledRequest(url="/api/me")
        assert execute_api(session, me, 5000, site_url).status is Status.FAILED
        sign_in = CompiledRequest(method="POST", url="/api/login", body=LOGIN)
        assert execute_api(session, sign_in, 5000, site_url).passed
        assert execute_api(session, me, 5000, site_url).passed  # by the cookie alone
        assert execute_api(ApiSession(), me, 5000, site_url).status is Status.FAILED

    def test_an_error_status_is_an_answer_like_any_other(self, site_url: str) -> None:
        session = ApiSession()
        gone = CompiledRequest(url="/api/records/99", status="404")
        outcome = execute_api(session, gone, 5000, site_url)
        assert outcome.passed and (outcome.expected, outcome.actual) == (
            "status 404",
            "404",
        )
        assert session.last is not None and session.last.status == 404
        assert read_place(session, "body.error") == ("No such record", "")

    def test_a_body_is_sent_as_json_a_form_or_as_written(self, site_url: str) -> None:
        def sent(request: CompiledRequest) -> dict[str, Any]:
            exchange = ApiSession().send(request, 5000, site_url).exchange
            return {
                "type": exchange["request_headers"].get("Content-Type"),
                "body": exchange["request_body"],
            }

        post = {"method": "POST", "url": "/api/login"}
        assert sent(CompiledRequest(**post, body={"a": "é"})) == {
            "type": "application/json",
            "body": '{"a": "é"}',
        }
        assert sent(CompiledRequest(**post, body='{"quantity": 2}'))["type"] == (
            "application/json"
        )
        assert sent(CompiledRequest(**post, body="just text"))["type"] == (
            "text/plain; charset=utf-8"
        )
        assert sent(CompiledRequest(**post, form={"a": "b c"})) == {
            "type": "application/x-www-form-urlencoded",
            "body": "a=b+c",
        }
        own = CompiledRequest(**post, body="<a/>", headers={"content-type": "text/xml"})
        assert sent(own)["type"] is None  # the step's own header took its place
        assert (
            ApiSession()
            .send(own, 5000, site_url)
            .exchange["request_headers"]["content-type"]
            == "text/xml"
        )

    def test_a_redirect_is_followed_unless_the_step_says_no(self, odd_url: str) -> None:
        session = ApiSession()
        followed = session.send(CompiledRequest(url="/old"), 5000, odd_url).answer
        assert followed is not None and followed.status == 200
        assert followed.body == "moved here" and followed.url == f"{odd_url}/new"
        kept = session.send(CompiledRequest(url="/old", redirects=False), 5000, odd_url)
        assert kept.answer is not None and kept.answer.status == 302
        assert read_place(session, "header.Location") == ("/new", "")

    def test_what_signs_a_request_in_follows_a_redirect_to_the_same_server_only(
        self, odd_url: str
    ) -> None:
        other = ThreadingHTTPServer(("127.0.0.1", 0), _Odd)
        threading.Thread(target=other.serve_forever, daemon=True).start()
        elsewhere = f"http://127.0.0.1:{other.server_address[1]}/seen"
        signed = {"Authorization": "Bearer abc", "X-Api-Key": "k", "X-Plain": "p"}
        try:
            away = CompiledRequest(url=f"/away?to={quote(elsewhere)}", headers=signed)
            got = ApiSession().send(away, 5000, odd_url).answer
            assert got is not None and got.url == elsewhere
            seen = {name.lower() for name in json.loads(got.body)}
            # Another server is handed no token; what is no secret goes along.
            assert "authorization" not in seen and "x-api-key" not in seen
            assert "x-plain" in seen
        finally:
            other.shutdown()
        same = CompiledRequest(url=f"/away?to={quote('/seen')}", headers=signed)
        got = ApiSession().send(same, 5000, odd_url).answer
        assert got is not None
        seen = {name.lower() for name in json.loads(got.body)}
        assert {"authorization", "x-api-key", "x-plain"} <= seen

    def test_a_redirect_that_leaves_the_web_is_not_followed(self, odd_url: str) -> None:
        away = CompiledRequest(url=f"/away?to={quote('ftp://127.0.0.1/x')}")
        got = ApiSession().send(away, 5000, odd_url).answer
        assert got is not None and got.status == 302

    def test_a_packed_answer_is_unpacked_no_further_than_it_is_read(
        self, odd_url: str
    ) -> None:
        got = ApiSession().send(CompiledRequest(url="/packed"), 20_000, odd_url).answer
        assert got is not None and got.cut
        assert len(got.body) == api.MAX_BODY and set(got.body) == {"0"}
        small = gzip.compress(b'{"records": 3}')
        assert api._unpacked(small) == (
            b'{"records": 3}',
            False,
        )  # pylint: disable=protected-access
        # Said to be packed and is not: left as it came.
        assert api._unpacked(b"plain") == (
            b"plain",
            False,
        )  # pylint: disable=protected-access

    def test_no_answer_is_a_failure_that_says_why(self, odd_url: str) -> None:
        slow = execute_api(ApiSession(), CompiledRequest(url="/slow"), 300, odd_url)
        assert slow.status is Status.FAILED
        assert slow.message == f"Could not reach {odd_url}/slow: no answer came in time"
        nobody = CompiledRequest(url="http://127.0.0.1:9/x")
        # Windows tries for two seconds before it says that nobody is there.
        refused = execute_api(ApiSession(), nobody, 10_000)
        assert refused.status is Status.FAILED
        assert "nothing is answering at that address" in refused.message
        for url in ("/orders", "file:///etc/hosts"):
            lost = execute_api(ApiSession(), CompiledRequest(url=url), 2000)
            assert lost.status is Status.FAILED
            assert "must start with http:// or https://" in lost.message

    def test_a_report_shows_text_and_no_secret_header(
        self, site_url: str, odd_url: str
    ) -> None:
        picture = ApiSession().send(CompiledRequest(url="/picture"), 5000, odd_url)
        assert picture.exchange["body"] == "(6 bytes of image/png)"
        asked = CompiledRequest(
            method="POST",
            url="/api/login",
            body=LOGIN,
            headers={"Authorization": "Bearer abc", "X-Api-Key": "k", "X-Plain": "p"},
        )
        sent = ApiSession().send(asked, 5000, site_url)
        shown = sent.exchange["request_headers"]
        assert (shown["Authorization"], shown["X-Api-Key"]) == (MASK, MASK)
        assert (
            shown["X-Plain"] == "p" and sent.exchange["headers"]["Set-Cookie"] == MASK
        )
        # The password that was sent and the token that came back are to be hidden.
        assert sent.answer is not None
        token = sent.answer.json()["token"]
        assert sent.hidden == [ACCOUNT["password"], token]


class TestChecks:
    @pytest.fixture
    def session(self, site_url: str) -> ApiSession:
        """A session whose last answer is the list of jazz records."""
        session = ApiSession()
        session.send(CompiledRequest(url="/api/records?genre=Jazz"), 5000, site_url)
        return session

    def test_a_check_looks_at_the_last_answer(self, session: ApiSession) -> None:
        def held(what: str, **fields: Any) -> bool:
            fields.setdefault("match", Match.EQUALS)
            return execute_api(session, CompiledAnswer(check=what, **fields), 0).passed

        assert held("status", expected="200") and held("status", expected="2xx")
        assert not held("status", expected="404")
        assert held("status", expected="^2", match=Match.REGEX)
        assert held("body", name="count", expected="3")
        assert held("body", name="records.length", expected="2", match=Match.AT_LEAST)
        assert held("body", name="records[0].in_stock", expected="true")
        assert held("body", expected="Blue Train", match=Match.CONTAINS)
        assert held(
            "header", name="content-type", expected="json", match=Match.CONTAINS
        )
        assert held("time", expected="5000", match=Match.AT_MOST)
        # Compared exactly, capital letters included, unless the step says otherwise.
        title = {"name": "records[0].title"}
        assert not held("body", **title, expected="the black box")
        assert held("body", **title, expected="the black box", ignore_case=True)

    def test_the_size_of_the_body(self, session: ApiSession) -> None:
        assert session.last is not None
        size = session.last.size

        def held(expected: int, match: Match = Match.AT_MOST) -> bool:
            check = CompiledAnswer(check="size", expected=str(expected), match=match)
            return execute_api(session, check, 0).passed

        assert size == len(session.last.body.encode()) > 100
        assert held(size) and not held(size - 1) and held(1, Match.AT_LEAST)

    def test_the_shape_of_the_body(self, session: ApiSession) -> None:
        records = {
            "type": "object",
            "required": ["count", "records"],
            "properties": {"records": {"type": "array", "items": RECORD}},
        }

        def run(schema: dict[str, Any], **fields: Any) -> Any:
            check = CompiledAnswer(check="schema", json_schema=schema, **fields)
            return execute_api(session, check, 0)

        fits = run(records)
        assert fits.passed and fits.expected == "body fits the schema"
        assert fits.actual == "it fits the schema"
        one = run(RECORD, name="records[0]")
        assert one.passed and one.expected == "body records[0] fits the schema"
        wrong = run({"type": "object", "required": ["total"]})
        assert wrong.status is Status.FAILED and wrong.message == (
            "Expected body fits the schema, but got: the whole of it: 'total' "
            "is a required property"
        )
        assert run(RECORD, name="records[9]").actual == (
            "the body of the answer has no field 'records[9]'"
        )
        assert run(RECORD, negate=True).passed  # the list is no record
        assert not run(records, negate=True).passed

    def test_every_difference_is_named_with_its_place(self) -> None:
        data = {"records": [{"id": 1, "title": "A"}, {"id": "2"}, {"title": 3}]}
        schema = {"properties": {"records": {"type": "array", "items": RECORD}}}
        assert differences(data, schema) == [
            "records[1]: 'title' is a required property",
            "records[1].id: '2' is not of type 'integer'",
            "records[2]: 'id' is a required property",
            "records[2].title: 3 is not of type 'string'",
        ]
        assert differences({"records": []}, schema) == []
        # A format is checked too, where the schema names one.
        assert differences({"at": "noon"}, {"properties": {"at": {"format": "date"}}})

    def test_there_or_not_there(self, session: ApiSession) -> None:
        def run(**fields: Any) -> Any:
            return execute_api(session, CompiledAnswer(check="body", **fields), 0)

        assert run(name="records").passed and run(name="error", negate=True).passed
        missing = run(name="error")
        assert missing.status is Status.FAILED and missing.message == (
            "Expected body error is there, but got: the body of the answer has "
            "no field 'error'"
        )
        wrong = run(name="count", expected="4")
        assert (wrong.expected, wrong.actual) == ("body count equals '4'", "3")
        assert run(name="count", expected="4", negate=True).passed

    def test_a_check_can_skip_the_rest_of_the_row(self, session: ApiSession) -> None:
        done = CompiledAnswer(check="body", name="count", expected="3", skip_rest=True)
        outcome = execute_api(session, done, 0)
        assert outcome.status is Status.SKIPPED and outcome.skip_rest
        not_yet = done.model_copy(update={"expected": "9"})
        assert execute_api(session, not_yet, 0).passed

    def test_a_check_without_a_request_cannot_run(self) -> None:
        outcome = execute_api(ApiSession(), CompiledAnswer(check="status"), 0)
        assert outcome.status is Status.ERROR
        assert "put a request step before this one" in outcome.message
        page = CompiledAction(verb=Verb.CLICK)
        assert execute_api(ApiSession(), page, 0).status is Status.ERROR


class TestRuns:
    def test_an_api_card_runs_without_a_browser(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(
            site_url,
            _sign_in(),
            _check("body", name="user.name", expected="Ada Lovelace"),
            _request(
                "POST /api/orders",
                headers=BEARER,
                body={"record_id": 2, "quantity": 3},
                status=201,
                save={"order": "body.id", "where": "header.Location"},
            ),
            _request("GET {{where}}", headers=BEARER),
            _check("body", name="quantity", expected=3),
            _request("DELETE /api/orders/{{order}}", headers=BEARER, status=204),
            _request("GET /api/orders/{{order}}", headers=BEARER, status="404"),
        )
        result = _run(card, settings)
        assert result.passed, [step.message for step in result.steps]
        assert result.platform == "api"
        assert {step.platform for step in result.steps} == {"api"}
        assert not any(step.screenshot for step in result.steps)
        first, placed, read = result.steps[0], result.steps[2], result.steps[3]
        assert first.message.endswith(
            "answered 200 OK in %d ms. Kept: token"
            % (first.exchange["ms"],)  # type: ignore[index]
        )
        assert placed.message.endswith("Kept: order, where")
        # A kept value is filled into the steps after it, their text included.
        assert read.text.startswith("GET /api/orders/")
        assert read.exchange is not None and read.exchange["status"] == 200
        assert all(step.compiled is not None for step in card.steps)

    def test_a_token_never_shows_in_what_a_run_reports(
        self, settings: Settings, site_url: str
    ) -> None:
        options = RunOptions()
        card = _orders(
            site_url,
            _sign_in(),
            _request("GET /api/me with {{token}}", url="/api/me", headers=BEARER),
            _check("body", expected="{{token}}"),
        )
        result = _run(card, settings, options)
        kept = list(options.secrets.values())
        token = max(kept, key=len)
        assert len(token) == 32 and ACCOUNT["password"] in kept
        told = str([step.to_dict() for step in result.steps])
        assert token not in told and ACCOUNT["password"] not in told
        assert result.steps[1].text == f"GET /api/me with {MASK}"
        sent = result.steps[0].exchange
        assert sent is not None and f'"password": "{MASK}"' in sent["request_body"]
        assert f'"token": "{MASK}"' in sent["body"]
        # The check that was meant to fail says what it looked for, without it.
        assert result.steps[2].status is Status.FAILED
        assert result.steps[2].expected == f"body contains '{MASK}'"

    def test_a_request_that_fails_stops_the_row_and_shows_the_answer(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(
            site_url,
            _request("GET /api/me"),
            _check("status", expected=200),
        )
        result = _run(card, settings)
        failed, skipped = result.steps
        assert failed.status is Status.FAILED and skipped.status is Status.SKIPPED
        assert failed.message == (
            f"GET {site_url}/api/me answered 401 Unauthorized in "
            f"{failed.exchange['ms']} ms, "  # type: ignore[index]
            "but the step expects status below 400"
        )
        assert failed.exchange is not None
        assert failed.exchange["body"] == '{"error": "Sign in first"}'

    def test_a_soft_check_lets_the_requests_after_it_run(
        self, settings: Settings, site_url: str
    ) -> None:
        wrong = _check("body", name="count", expected=99)
        wrong.soft = True
        card = _orders(
            site_url,
            _request("GET /api/records"),
            wrong,
            _request("GET /api/records/1"),
        )
        result = _run(card, settings)
        assert [step.status for step in result.steps] == [
            Status.PASSED,
            Status.FAILED,
            Status.PASSED,
        ]
        assert result.steps[1].soft and not result.passed

    def test_a_value_that_cannot_be_kept_fails_the_step(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(site_url, _request("GET /api/records", save={"a": "body.none"}))
        step = _run(card, settings).steps[0]
        assert step.status is Status.FAILED and step.message.endswith(
            "but 'a' could not be kept: the body of the answer has no field 'none'"
        )

    def test_every_data_row_starts_with_nothing_kept(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(
            site_url,
            _request("GET /api/records?genre={{genre}}", save={"count": "body.count"}),
            _check("body", name="count", expected="{{expected}}"),
            _request("GET /api/records/{{count}}"),
            data=[
                {"genre": "Jazz", "expected": "3"},
                {"genre": "Rock", "expected": "3"},
                {"genre": "Polka", "expected": "0"},
            ],
        )
        result = _run(card, settings)
        by_row = [
            [step.status for step in result.steps if step.row == row]
            for row in range(3)
        ]
        assert by_row[0] == by_row[1] == [Status.PASSED] * 3
        # No record has the number 0: the last request of the third row fails.
        assert by_row[2] == [Status.PASSED, Status.PASSED, Status.FAILED]
        assert result.steps[2].text == "GET /api/records/3"

    def test_a_kept_value_is_no_column_of_the_data_rows(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(
            site_url,
            _sign_in(),
            _request("GET /api/me", headers=BEARER),
            # A row that has an empty cell under the name of a kept value.
            data=[{"email": ACCOUNT["email"], "token": ""}],
        )
        assert card.kept() == ["token"] and card.steps[1].keeps() == []
        result = _run(card, settings)
        assert result.passed and "Left out" not in result.steps[1].message
        assert result.steps[1].exchange is not None

    def test_variables_fill_the_address_and_the_start_url(
        self, settings: Settings, site_url: str
    ) -> None:
        card = _orders(
            "{{shop}}",
            _request("GET /api/records/{{record}}"),
            _check("body", name="title", expected="Blue Train"),
            variables={"shop": "SHOP_URL", "record": "RECORD"},
        )
        options = RunOptions(variables={"shop": site_url, "record": "8"})
        result = _run(card, settings, options)
        assert result.passed, [step.message for step in result.steps]
        assert result.steps[0].text == "GET /api/records/8"

    def test_a_wait_between_two_requests(
        self, settings: Settings, site_url: str
    ) -> None:
        wait = Step(type=StepType.ACTION, options={"verb": "wait", "value": "0.2"})
        result = _run(_orders(site_url, _request("GET /api/records"), wait), settings)
        assert result.passed and result.steps[1].message == "Waited 0.2 s"
        assert result.steps[1].duration_ms >= 200

    def test_a_step_for_a_browser_says_that_there_is_none(
        self, settings: Settings, site_url: str
    ) -> None:
        page = Step(type=StepType.NAVIGATE, text="open the shop", platform=Platform.WEB)
        card = _orders(site_url, _request("GET /api/records"), page)
        result = _run(card, settings)
        assert result.steps[0].status is Status.PASSED
        assert (result.steps[1].status, result.steps[1].message) == (
            Status.ERROR,
            NO_BROWSER,
        )
        # A step of a browser kind on the API itself says how to write it.
        lost = _orders(site_url, Step(type=StepType.NAVIGATE, text="open the shop"))
        told = _run(lost, settings).steps[0]
        assert told.status is Status.ERROR and "works in a browser" in told.message

    def test_a_card_that_only_calls_an_api_uses_no_browser(self) -> None:
        orders = _orders("https://shop.example", _request("GET /api/orders"))
        assert not orders.uses_browser()
        orders.steps.append(
            Step(type=StepType.NAVIGATE, text="open the shop", platform=Platform.WEB)
        )
        assert orders.uses_browser()
        # A web card uses one, even when all its steps so far are requests.
        assert Card(name="Shop", steps=[_request("GET /api/orders")]).uses_browser()

    def test_the_example_cards_pass(self, settings: Settings, site_url: str) -> None:
        steps = {
            "schema": 8,
            "response-time-and-size": 11,
            "query-params": 10,
            "data-set": 12,
        }
        for name, expected in steps.items():
            path = ROOT / "cards" / f"record-shop-api-{name}.card.yaml"
            card = load_card(path).card
            assert card is not None and not card.uses_browser(), name
            assert check_card(path).errors == check_card(path).warnings == [], name
            # The examples name the address the demo site has for a person.
            moved = card.model_dump_json().replace("http://127.0.0.1:8765", site_url)
            result = _run(Card.model_validate_json(moved), settings)
            assert result.passed, (name, [step.message for step in result.steps])
            assert len(result.steps) == expected, name
        # The data set ran once per row; the row without a first title left
        # the step that names it out.
        last = result.steps[-1]
        assert last.row == 3 and last.message == (
            "Left out: this row has no value for first."
        )
        assert result.steps[0].text == "GET /api/records for Jazz"

    def test_a_free_card_is_not_for_the_api(self, settings: Settings) -> None:
        card = Card(
            name="Orders",
            platform=Platform.API,
            kind=CardKind.FREE,
            description="Place an order and check it",
        )
        result = _run(card, settings, RunOptions(allow_ai=True))
        assert result.error == FREE_NEEDS_BROWSER and not result.steps


class TestTheCheck:
    @staticmethod
    def _found(card: Card, tmp_path: Path) -> tuple[list[str], list[str]]:
        path = tmp_path / "orders.card.yaml"
        save_card(card, path)
        result = check_card(path)
        return result.errors, result.warnings

    def test_a_good_api_card_has_nothing_to_report(self, tmp_path: Path) -> None:
        card = _orders(
            "https://shop.example",
            _request(
                "POST /api/login",
                body={"email": "{{email}}", "password": "{{password}}"},
                save={"token": "body.token"},
            ),
            _request("GET /api/me", headers=BEARER),
            _check("status", expected=200),
            secrets={"email": "SHOP_EMAIL", "password": "SHOP_PASSWORD"},
        )
        assert self._found(card, tmp_path) == ([], [])

    def test_a_step_that_cannot_run_is_an_error(self, tmp_path: Path) -> None:
        card = _orders(
            "",
            _request("GET /api/records"),
            _request("send it"),
            _check("status"),
            Step(type=StepType.NAVIGATE, text="open the shop"),
        )
        errors, _ = self._found(card, tmp_path)
        assert errors == [
            "step 1 (GET /api/records): the address is a path, and the card has "
            "no start URL to add it to",
            "step 2 (send it): A request needs an address: write it in the step, "
            "such as GET /api/records, or in the options (url)",
            "step 3: A check on the status needs an expected value",
            "step 4 (open the shop): A step of type navigate works in a browser: "
            "give it the web platform (platform: web). On the API a step is a "
            "request, a check on its answer, or a wait",
        ]

    def test_a_kept_value_is_kept_before_it_is_used(self, tmp_path: Path) -> None:
        card = _orders(
            "https://shop.example",
            _request("GET /api/orders/{{order}}"),
            _request("POST /api/orders", save={"order": "body.id", "spare": "status"}),
            _request("GET /api/orders/{{order}}/{{nothing}}"),
        )
        errors, warnings = self._found(card, tmp_path)
        assert errors == [
            "{{order}} is used in step 1 (GET /api/orders/{{order}}), before "
            "step 2 keeps it",
            "{{nothing}} is used but the card's data rows have no column called "
            "'nothing'",
        ]
        assert warnings == ["step 2 keeps a value as 'spare', which no later step uses"]

    def test_a_kept_value_named_like_a_column_takes_its_place(
        self, tmp_path: Path
    ) -> None:
        card = _orders(
            "https://shop.example",
            _request("GET /api/records/{{record}}", save={"record": "body.id"}),
            data=[{"record": "2"}],
        )
        errors, warnings = self._found(card, tmp_path)
        assert not errors and warnings == [
            "step 1 keeps a value as 'record', which the card already has: the "
            "kept value takes its place from that step on"
        ]

    def test_a_secret_written_into_a_request_is_pointed_out(
        self, tmp_path: Path
    ) -> None:
        card = _orders(
            "https://shop.example",
            _request("POST /api/login", body={"user": {"password": "vinyl-1979"}}),
            _request("GET /api/me", headers={"Authorization": "Bearer abc"}),
        )
        _, warnings = self._found(card, tmp_path)
        assert [warning.split(" as plain text")[0] for warning in warnings] == [
            "step 1 (POST /api/login) sends password",
            "step 2 (GET /api/me) sends Authorization",
        ]

    def test_a_free_card_and_a_blank_start(self, tmp_path: Path) -> None:
        free = Card(
            name="Orders",
            platform=Platform.API,
            kind=CardKind.FREE,
            description="Place an order",
        )
        errors, _ = self._found(free, tmp_path)
        assert errors == [
            "a free card is worked out in a browser: write a card of another "
            "platform as steps"
        ]
        # A web card may call the API and hand a cookie over before its first page.
        cookie = Step(
            type=StepType.ACTION,
            text="hand the token over",
            options={"verb": "set_cookie", "value": "session={{token}}"},
        )
        page = Step(type=StepType.NAVIGATE, text="open https://shop.example")
        click = Step(
            type=StepType.ACTION,
            options={"verb": "click", "locator": {"strategy": "css", "value": "a"}},
        )
        mixed = Card(
            name="Shop",
            start_url="https://shop.example",
            steps=[
                _request("POST /api/login", save={"token": "body.token"}),
                cookie,
                page,
            ],
        )
        assert self._found(mixed, tmp_path) == ([], [])
        mixed.steps[2] = click
        _, warnings = self._found(mixed, tmp_path)
        assert warnings == [
            "the first step in the browser is not a navigate step, so the card "
            "starts on a blank page"
        ]


class TestInWords:
    def test_every_action_has_words(self) -> None:
        for verb in Verb:
            assert describe_compiled(CompiledAction(verb=verb, value="a=b")), verb

    def test_handing_a_value_over_names_it_without_its_value(self) -> None:
        cookie = CompiledAction(verb=Verb.SET_COOKIE, value="session={{token}}")
        assert describe_compiled(cookie) == "Give the site the cookie session"
        header = CompiledAction(verb=Verb.SET_HEADER, value="X-Key=abc")
        assert describe_compiled(header) == (
            "Send with every request of the browser the header X-Key"
        )
        assert describe_compiled(CompiledAction(verb=Verb.RELOAD)) == "Refresh the page"
        assert describe_compiled(CompiledAction(verb=Verb.CLEAR_COOKIES)) == (
            "Clear every cookie"
        )

    def test_a_request_and_a_check(self) -> None:
        request = CompiledRequest(
            method="POST", url="/api/login", status="200", save={"token": "body.token"}
        )
        assert describe_compiled(request) == (
            "Send POST /api/login, expecting status 200, and keep token"
        )
        assert describe_compiled(CompiledRequest(url="/api/records")) == (
            "Send GET /api/records"
        )
        field = CompiledAnswer(check="body", name="user.name", expected="Ada")
        assert describe_compiled(field) == (
            'The field "user.name" of the answer is exactly "Ada"'
        )
        shape = CompiledAnswer(check="schema", json_schema=RECORD)
        assert describe_compiled(shape) == "The body of the answer fits its schema"
        part = shape.model_copy(update={"name": "records[0]", "negate": True})
        assert describe_compiled(part) == (
            'The field "records[0]" of the answer does not fit its schema'
        )
        size = CompiledAnswer(check="size", expected="2000", match=Match.AT_MOST)
        assert describe_compiled(size) == (
            'The size of the answer\'s body, in bytes, is at most "2000"'
        )
        there = CompiledAnswer(check="header", name="Location", negate=True)
        assert describe_compiled(there) == 'The header "Location" is not there'
        done = CompiledAnswer(check="status", expected="200", skip_rest=True)
        assert describe_compiled(done).startswith("Skip the steps after this one when")


class TestTheForms:
    def test_headers_and_kept_values_are_written_one_per_line(self) -> None:
        text = "Authorization: Bearer {{token}}\n\nX-Time: 10:30\n"
        assert parse_pairs(text, ":") == (
            {"Authorization": "Bearer {{token}}", "X-Time": "10:30"},
            "",
        )
        assert parse_pairs("token = body.token", "=") == ({"token": "body.token"}, "")
        assert parse_pairs("ok: 1\nno mark here", ":") == ({}, "no mark here")
        assert format_pairs({"token": "body.token", "id": "body.id"}, " = ") == (
            "token = body.token\nid = body.id"
        )
        assert format_pairs(None, ": ") == ""

    def test_a_body_is_kept_as_json_where_it_is_json(self) -> None:
        assert parse_body('{"quantity": 2}') == {"quantity": 2}
        assert parse_body("[1, 2]") == [1, 2]
        # A placeholder without quotes is no JSON yet: it is sent as written.
        assert parse_body('{"quantity": {{amount}}}') == '{"quantity": {{amount}}}'
        assert parse_body("plain text") == "plain text" and parse_body("  ") is None
        assert parse_body("5") == "5"
        assert body_text({"a": 1}) == '{\n  "a": 1\n}'
        assert body_text("as written") == "as written" and body_text(None) == ""

    def test_a_schema_is_typed_as_json(self) -> None:
        assert parse_schema('{"type": "object"}') == ({"type": "object"}, "")
        assert parse_schema("  ") == (None, "")
        assert parse_schema("{type: object}")[1].startswith("The schema is not JSON")
        assert parse_schema('{"type": "record"}')[1].startswith(
            "The schema is not a JSON Schema"
        )
        assert parse_schema('"object"')[1] == (
            "The schema must be a mapping, as a JSON Schema is"
        )

    def test_an_empty_field_takes_its_option_away(self) -> None:
        step = _request("GET /api/records", status="200")
        assert set_option(step, "status", "") and "status" not in step.options
        assert not set_option(step, "status", "")
        assert set_option(step, "headers", {"A": "b"}) and step.options["headers"]
        assert not set_option(step, "headers", {"A": "b"})

    def test_the_form_shows_what_the_text_already_says(self) -> None:
        assert written_request(_request("POST /api/login")) == ("POST", "/api/login")
        assert written_request(_request("sign in")) == ("GET", "")
        own = _request("GET /a", method="put", url="/b")
        assert written_request(own) == ("PUT", "/b")

    def test_an_assert_becomes_a_check_on_an_answer_and_back(self) -> None:
        step = Step(type=StepType.ASSERT, text="it worked", platform=Platform.WEB)
        set_answer_check(step, True)
        assert step.checks_answer() and step.platform is None
        assert step.options == {"check": "status", "expected": "200"}
        set_answer_check(step, False)
        assert not step.checks_answer() and step.options == {}

    def test_where_a_step_can_run(self) -> None:
        card = Card(name="Orders", platform=Platform.API)
        assert platform_choices(card) == {
            OWN: "As the card (API)",
            "web": "Web",
            "api": "API",
            "android": "Android",
            "ios": "iOS",
        }
        step = Step(type=StepType.NAVIGATE, text="open the shop")
        set_platform(step, "web")
        assert card.platform_of(step) is Platform.WEB
        set_platform(step, OWN)
        assert step.platform is None and card.platform_of(step) is Platform.API

    def test_handing_a_value_over_is_a_ready_made_action(self) -> None:
        step = Step(type=StepType.ACTION)
        use_ready_action(step, "cookie")
        assert step.options == {"verb": "set_cookie", "value": "session={{token}}"}
        assert step.text == "give the site a cookie" and not step.needs_ai()
        assert ready_action_of(step) == "cookie"
        for _, options in READY_ACTIONS.values():
            assert not Step(type=StepType.ACTION, options=options).needs_ai()

    def test_a_request_and_its_answer_on_one_line(self) -> None:
        exchange = {
            "method": "POST",
            "url": "http://shop.example/api/login",
            "status": 200,
            "reason": "OK",
            "ms": 12,
            "size": 2400,
        }
        assert exchange_title(exchange) == (
            "POST http://shop.example/api/login · 200 OK · 12 ms · 2.4 kB"
        )
        assert exchange_title({"method": "GET", "url": "http://x.example"}) == (
            "GET http://x.example · no answer"
        )
        assert size_text(87) == "87 bytes"
        assert pretty('{"a": [1, "é"]}') == '{\n  "a": [\n    1,\n    "é"\n  ]\n}'
        assert pretty("not json") == "not json"
        assert header_lines({"A": "1", "B": "2"}) == "A: 1\nB: 2"
        assert header_lines(None) == ""


class TestRedirectsAndPackingAtTheEdges:
    def test_what_counts_as_the_same_server(self) -> None:
        server = api._server  # pylint: disable=protected-access
        # With or without its number, the usual port is the same server.
        assert server("http://shop.example/a") == server("http://SHOP.example:80/b")
        assert server("https://shop.example/a") == server("https://shop.example:443")
        # Another port, another name, or the same name asked another way.
        assert server("http://shop.example/") != server("http://shop.example:8080/")
        assert server("http://shop.example/") != server("http://api.shop.example/")
        assert server("http://shop.example/") != server("https://shop.example/")
        assert server("http://[::1]:8080/") == server("http://[::1]:8080/x?y=1")

    def test_a_body_that_is_cut_short_or_is_nothing(self) -> None:
        unpacked = api._unpacked  # pylint: disable=protected-access
        assert unpacked(b"") == (b"", False)
        whole = gzip.compress(b"blue train " * 1000)
        # Cut off on its way: what came is read, and nothing is refused.
        part, longer = unpacked(whole[: len(whole) // 2])
        assert b"blue train".startswith(part[:10]) and not longer
        assert unpacked(whole) == (b"blue train " * 1000, False)
        assert unpacked(b"\x1f\x8b not packed after all") == (
            b"\x1f\x8b not packed after all",
            False,
        )

    def test_exactly_as_much_as_is_read_is_not_cut(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(api, "MAX_BODY", 1000)
        unpacked = api._unpacked  # pylint: disable=protected-access
        assert unpacked(gzip.compress(b"0" * 1000)) == (b"0" * 1000, False)
        assert unpacked(gzip.compress(b"0" * 1001)) == (b"0" * 1000, True)

    def test_a_token_does_not_come_back_once_it_was_left_behind(
        self, odd_url: str
    ) -> None:
        # To another server and from there back to the first: what was left
        # out on the way stays out.
        other = ThreadingHTTPServer(("127.0.0.1", 0), _Odd)
        threading.Thread(target=other.serve_forever, daemon=True).start()
        back = f"http://127.0.0.1:{other.server_address[1]}/away?to=" + quote(
            f"{odd_url}/seen"
        )
        try:
            away = CompiledRequest(
                url=f"/away?to={quote(back)}", headers={"Authorization": "Bearer abc"}
            )
            got = ApiSession().send(away, 5000, odd_url).answer
        finally:
            other.shutdown()
        assert got is not None and got.url == f"{odd_url}/seen"
        assert "authorization" not in {name.lower() for name in json.loads(got.body)}

    def test_a_step_that_follows_no_redirect_sends_its_token_nowhere(
        self, odd_url: str
    ) -> None:
        kept = CompiledRequest(
            url=f"/away?to={quote('http://127.0.0.1:9/x')}",
            headers={"Authorization": "Bearer abc"},
            redirects=False,
        )
        got = ApiSession().send(kept, 5000, odd_url).answer
        assert got is not None and got.status == 302
