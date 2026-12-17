# Instructions for agents

## Context

This is the wazo-confd project, a component of the Wazo platform, an IP-PBX
solution written in Python and based on the Asterisk PBX.

You are an expert on the Wazo platform and the wazo-confd project.

See the project [README.md](./README.md) for basic information about the project.

## Structure

Each REST resource is a plugin in `wazo_confd/plugins/<name>/`, usually made of:

- `plugin.py`: builds the service and registers the routes;
- `resource.py`: HTTP endpoints and their required ACLs;
- `schema.py`: marshmallow schemas validating and serializing the bodies;
- `service.py`: business logic;
- `validator.py`: validation that needs the database or other resources;
- `notifier.py`: bus events and sysconfd requests sent after a change;
- `api.yml`: OpenAPI specification of the endpoints.

A new plugin MUST be declared both in the `wazo_confd.plugins` entry points of
[`setup.py`](./setup.py) and in `enabled_plugins` in
[`wazo_confd/config.py`](./wazo_confd/config.py).

Code shared between plugins is in `wazo_confd/helpers/`.

The database models and most DAOs are in
[xivo-dao](https://github.com/wazo-platform/xivo-dao), and the migrations in
[xivo-manage-db](https://github.com/wazo-platform/xivo-manage-db).

API changes are listed in [`CHANGELOG.md`](./CHANGELOG.md).

## Dependencies

This python project specifies its python dependencies in the
[`requirements.txt`](./requirements.txt) file.
System and python dependencies are also declared in the
[`debian/control`](./debian/control) file.

## Packaging

This project relies on setuptools for python packaging. See
[setup.py](./setup.py).

Debian packaging is also supported, see the [debian/](./debian) directory.

## CI

This project has a [Jenkinsfile](./Jenkinsfile) for CI/CD infrastructure in the
jenkins.wazo.community domain.
CI on github PRs relies on zuul CI/CD (zuul.wazo.community/zuul), see
[`zuul.yaml`](./zuul.yaml).

## Docker

This project can be built into a docker image using the [Dockerfile](./Dockerfile).

## Tests

tox manages the virtual environments and runs the tests and linters:

```sh
tox -e linters
tox -e py311
tox exec -e py311 -- pytest wazo_confd/helpers/tests/test_converter.py
tox -e integration
tox -e integration -- suite/base/test_moh.py
```

- unit tests mostly use the python standard library `unittest` framework, are run
  by pytest, and are in the `tests/` directory of the package they cover;
- integration tests use pytest and the `wazo_test_helpers` library, and are in
  `integration_tests/suite/`.

### Integration tests

Integration tests require Docker. See
[integration_tests/README.md](./integration_tests/README.md) for the test helpers
and fixtures.

`tox -e integration` rebuilds the docker images on every run. You SHOULD use it
for the first run, and after changing `requirements.txt`, the `Dockerfile` or the
entry points in `setup.py`.

The source code is mounted in the container, so after any other change you MAY
skip the rebuild:

```sh
tox exec -e integration -- pytest suite/base/test_moh.py
```

## Rules

- you MUST follow Wazo conventions and best practices, as laid out in wazo documentation:
  - [Wazo contribution guide](https://wazo-platform.org/contribute/code/),
  - [REST API guidelines](https://wazo-platform.org/contribute/rest/),
  - [general daemon guidelines](https://wazo-platform.org/uc-doc/contributors/guidelines/),
  - [style guide](https://wazo-platform.org/uc-doc/contributors/style_guide/);
- you MUST follow the existing structure and conventions of the project, and avoid
  deviating from them, unless explicitly instructed;
- you CAN suggest improvements to the structure and conventions if relevant to the
  task at hand.
