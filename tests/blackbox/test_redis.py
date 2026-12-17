from io import BytesIO
from uuid import uuid4

from pytest import fixture, mark, raises
from redis import Redis
from yellowbox.containers import download_file

from yellowbox_redis import DEFAULT_RDB_PATH, RedisService


@mark.parametrize("spinner", [True, False])
def test_make_redis(docker_client, spinner):
    with RedisService.run(docker_client, spinner=spinner):
        pass


@mark.asyncio
async def test_connection_works_async(docker_client):
    async with RedisService.arun(docker_client) as redis:
        with redis.client() as client:
            client.set("a", 12)
            assert client.get("a") == b"12"


@fixture(scope="module")
def redis(docker_client):
    with RedisService.run(docker_client) as service:
        yield service


@fixture
def key_prefix() -> str:
    return uuid4().hex


def test_connection_works(redis, key_prefix):
    with redis.client() as client:
        client.set(key_prefix + "a", 12)
        assert client.get(key_prefix + "a") == b"12"


def test_reset_state(redis, key_prefix):
    with redis.client() as client:
        client.set(key_prefix + "a", 12)
        redis.reset_state()
        assert not client.keys()


def test_set_state(redis, key_prefix):
    redis.set_state(
        {key_prefix + "a": 12, key_prefix + "b": {"i": 0, "am": 2, "hungry": 3}, key_prefix + "c": [2, 3, 5, 7, 11]}
    )
    client: Redis
    with redis.client() as client:
        assert client.get(key_prefix + "a") == b"12"
        assert client.hgetall(key_prefix + "b") == {b"i": b"0", b"am": b"2", b"hungry": b"3"}
        assert client.lrange(key_prefix + "c", 0, -1) == [b"2", b"3", b"5", b"7", b"11"]


def test_custom_client_cls(redis):
    with redis.client(client_cls=Redis) as client:
        assert client.ping()


def test_set_rdb_rejects_running_server(redis):
    with raises(RuntimeError, match="Server already started"):
        redis.set_rdb(BytesIO(b"unused"))


def test_redis_file_loads_existing_database(docker_client):
    with RedisService.run(docker_client, spinner=False) as source:
        with source.client() as client:
            client.set("persisted", "value")
            client.save()
        downloaded = download_file(source.container, DEFAULT_RDB_PATH)
        try:
            payload = downloaded.read()
        finally:
            downloaded.close()

    with (
        RedisService.run(docker_client, redis_file=BytesIO(payload), spinner=False) as restored,
        restored.client() as client,
    ):
        assert client.get("persisted") == b"value"
