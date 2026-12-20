# yellowbox-redis

Yellowbox service that runs Redis in Docker for black-box tests. Derived from [Yellowbox](https://github.com/biocatchltd/yellowbox) (`yellowbox.extras.redis`).

## Installation

```bash
pip install yellowbox-redis
```

Docker is required to run the service.

## Usage

```python
from yellowbox.clients import docker_client

from yellowbox_redis import RedisService


def test_black_box():
    with docker_client() as client, RedisService.run(client) as redis:
        with redis.client() as redis_client:
            redis_client.set("foo", "bar")
            assert redis_client.get("foo") == b"bar"
```

## License

MIT. See [LICENSE](LICENSE).
