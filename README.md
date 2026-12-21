# Simple ServiceTag Generator

[![Build on main](https://github.com/saschatrebbin/simple-servicetag-generator/actions/workflows/create-docker-image.yml/badge.svg?branch=main&event=push)](https://github.com/saschatrebbin/simple-servicetag-generator/actions/workflows/create-docker-image.yml)
[![License AGPL v3](https://img.shields.io/badge/license-AGPL%20v3-blue)](LICENSE)

## Overview

Simple ServiceTag Generator is a lightweight, self-hosted HTTP service for generating readable service tags, paired long and short identifiers, word-based passwords and Nano IDs. Generation is stateless and requires no database.

## Features

- Generate one value or a batch of up to 1,000 distinct results with the V2 API.
- Set word and digit counts, choose separators or Nano ID character groups, and add literal prefixes and suffixes.
- Use text, JSON, XML or CSV in scripts, or copy results from an HTML page.
- Explore the [built-in API help](#api-help) in a browser or request it as JSON.

## Quick start

With Docker running, start the stable image on your local machine.

```bash
docker run --rm \
  --name simple-servicetag-generator \
  -p 127.0.0.1:3000:3000 \
  ghcr.io/saschatrebbin/simple-servicetag-generator:stable
```

Open [the help page](http://localhost:3000/help.html) or request an identifier with curl in a second terminal.

```bash
curl http://localhost:3000/v2/identifier
```

One possible result is `Alfa-Bravo-Charlie-Delta-Echo-042 (ABCDE-042)`. Both forms refer to the same draw. Press Ctrl+C in the first terminal to stop the container.

## Installation and deployment

Choose one of the following alternatives. Stop any previous instance using port 3000 first.

### Docker Compose

Save this as `compose.yaml` in a new directory and run `docker compose up -d` there. Use `docker compose down` in the same directory to remove the stack.

```yaml
services:
  app:
    image: ghcr.io/saschatrebbin/simple-servicetag-generator:stable
    ports:
      - "127.0.0.1:3000:3000"
    restart: unless-stopped
```

Use `:stable` for regular operation. `:master` is a compatibility alias, `:candidate` is for acceptance testing and `:build-…` identifies a workflow build. Tags can move. To pin an exact image, replace the tag with `@sha256:<digest>` using the recorded digest's hexadecimal value. See [container candidates and releases](docs/workflows.md#container-candidates-and-releases).

### Local Python installation

From the repository root, use Python 3.14 and a POSIX shell.

```bash
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r app/requirements.txt
APP_IP=127.0.0.1 python app/simple-servicetag-generator.py
```

Direct execution normally imports the adjacent `app/bottle.py`. The image installs the pinned Bottle package instead. Tests prefer the installed package and check that it matches the bundled copy.

### Building the container image

Run these commands from the repository root to test your checkout locally.

```bash
docker build -t simple-servicetag-generator:local .
docker run --rm -p 127.0.0.1:3000:3000 simple-servicetag-generator:local
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_IP` | `0.0.0.0` | Address on which the HTTP server listens |
| `APP_PORT` | `3000` | HTTP port inside the application environment |
| `APP_DEBUG` | `false` | Bottle debug mode, which can expose diagnostic details |

For example, with the Python environment active, run `APP_IP=127.0.0.1 APP_PORT=8080 python app/simple-servicetag-generator.py` to listen on local port 8080.

In Docker, leave the internal bind address at its default. To change only the host port, use `-p 127.0.0.1:8080:3000`. The loopback address limits publication to the Docker host. Keep debugging disabled during normal operation. See [configuration and deployment](docs/architecture.md#5-configuration-and-deployment) for accepted debug values and startup errors.

## API routes and usage help

Use HTTP GET for all routes. V2 is actively developed and can introduce incompatible changes in place. Check the [V2 migration guide](docs/api-v2-migration.md) before upgrading clients. V1 remains supported for compatibility.

### V2 generators

| Preferred path | Alias | Result and main options |
| --- | --- | --- |
| `/v2/password` | `/api/v2/password` | A word-based password with configurable `wordlist`, `words`, `numbers` and `separator` |
| `/v2/identifier` | `/api/v2/identifier` | Long and short labels from the same words and digits, with the same options as Password |
| `/v2/nanoid` | `/api/v2/nanoid` | A random string with configurable `length` and character groups (`digits`, `lower`, `upper`, `special`) |

All three accept `count` (1–1,000), `prefix` and `suffix`. Include any desired punctuation in the prefix or suffix itself. URL-encode special characters. See [API conventions](docs/api-conventions.md) for all defaults, limits, allowed characters and errors.

### V2 word list catalogue

Fetch the available lists, then download a mapping for local use. Your text stays on your device. Both paths default to JSON and also accept the `/api/v2/` prefix.

```bash
curl 'http://localhost:3000/v2/wordlists'
curl 'http://localhost:3000/v2/wordlists/din5009-2022'
curl 'http://localhost:3000/v2/wordlists/international.csv'
```

Open `/v2/wordlists.html` to browse the tables or `/v2/wordlists/help.html` for usage. See the [catalogue contract and download credits](docs/wordlists.md#catalogue-api) before redistributing data.

### V1 generators

Each returns one unwrapped value without a trailing newline. Format suffixes are unavailable.

| Generator | Preferred path | Alias |
| --- | --- | --- |
| Service tag | `/v1/servicetag` | `/v1/new` |
| Simple password | `/v1/simple-password` | `/v1/simplepassword` |
| Long password | `/v1/long-password` | `/v1/longpassword` |
| Short token | `/v1/short-token` | — |

### Output formats

Append a suffix to a V2 generator path before the query string. Plain text is the default, with one result per line. Use `.txt` for an explicit suffix (`.text` is an alias). JSON (`.json`) and XML (`.xml`) include a collection of results and effective settings even for one result. CSV (`.csv`) includes a header and result rows. HTML (`.html`) presents the results in a browser.

### Usage examples

Password and Identifier use [the international word list](docs/wordlists.md) by default. Select German spelling words with `wordlist=din5009-2022` or the project ASCII variant with `wordlist=din5009-2022-ascii`. JSON and XML report its name and size even when you omit the parameter.

```bash
# One password with four words and three digits
curl 'http://localhost:3000/v2/password?words=4&numbers=3'

# German identifiers and ASCII word components
curl 'http://localhost:3000/v2/identifier.json?wordlist=din5009-2022'
curl 'http://localhost:3000/v2/password.txt?wordlist=din5009-2022-ascii'

# Five passwords in a JSON data array
curl 'http://localhost:3000/v2/password.json?count=5&wordlist=international'

# A 16-character Nano ID and a separate CSV batch of ten IDs
curl 'http://localhost:3000/v2/nanoid?length=16'
curl 'http://localhost:3000/v2/nanoid.csv?count=10'

# Add the same prefix to both forms of an identifier
curl 'http://localhost:3000/v2/identifier.json?prefix=SRV-'
```

An illustrative response to the last request, formatted for readability:

```json
{
  "data": [
    {"long": "SRV-Alfa-Bravo-Charlie-Delta-Echo-042", "short": "SRV-ABCDE-042"}
  ],
  "meta": {"count": 1, "words": 5, "numbers": 3, "separator": "-", "prefix": "SRV-", "suffix": "",
           "wordlist": "international", "wordlist_size": 26}
}
```

### Browser interface

Open [a batch of five passwords](http://localhost:3000/v2/password.html?count=5) to [copy individual or multiple results](docs/api-conventions.md#copying-results-in-a-browser). The English pages also support manual selection when JavaScript or clipboard access is unavailable.

### API help

`/help` lists each function once with its paths, aliases and detail links. Append `/help` to any base route, including an alias or `/health`, for details. Help defaults to JSON independently of generator formats.

```bash
curl http://localhost:3000/help
curl http://localhost:3000/v2/nanoid/help
```

For the browser view, visit [the overview](http://localhost:3000/help.html) or [Nano ID help](http://localhost:3000/v2/nanoid/help.html). The alias `/api/v2/nanoid/help.html` shows the same information. Both representations use [the same help data](app/api-help.json). See [API groups and request handling](docs/architecture.md#3-api-groups-and-request-handling) for help lookup and errors.

### Health endpoint

```bash
curl http://localhost:3000/health
```

The unversioned endpoint returns JSON with `status`, `timestamp`, `uptime_seconds` and `requests_processed`.

## Security and limitations

- **Uniqueness:** Successful V2 batches contain distinct passwords, short identifier forms or Nano ID random parts. The service keeps no registry. Enforce uniqueness in the receiving system across requests or installations.
- **Passwords and tokens:** The code and word list are public. Entropy depends on the configuration, and short outputs can have small search spaces. Assess suitability for your use case before relying on any value as a secret. See [cryptographic foundations and limitations](docs/cryptography.md).
- **Sensitive data:** Consider who can see terminal output, logs, browser pages and clipboard history. Avoid logging generated secrets. The service does not clear the clipboard.
- **Network access:** The standalone server uses HTTP and has no built-in authentication or rate limiting. Before exposing it beyond localhost, provide TLS, access controls and appropriate logging protection, for example through a reverse proxy.

## Local diagnostics

Check the installed modules, settings, help, templates, word lists and generators without starting the web server.

```bash
python app/diagnostics.py
python app/diagnostics.py --check generators --json
docker compose exec -T app python diagnostics.py
```

Use [local diagnostics](docs/runbooks/local-diagnostics.md) for installation problems and `/health` to check the running service over HTTP.

## Development and testing

With the Python environment active and Node.js 24 available, run the suite from the repository root.

```bash
python -m unittest discover -s tests -v
```

This includes the Node.js clipboard tests. Node.js is only needed for testing. When generator behaviour changes, update the corresponding [help entry](app/api-help.json) and documentation in the same change.

Pull requests targeting `main` and pushes to `main` run tests and smoke-test a temporary image without publishing it. See [running tests](docs/workflows.md#running-tests) for individual commands and the separate test workflow on `development`.

## Documentation

- [Scope](docs/scope.md) and [architecture](docs/architecture.md)
- [API conventions](docs/api-conventions.md) and [V2 migration guide](docs/api-v2-migration.md)
- [Cryptographic foundations](docs/cryptography.md)
- [Project workflows](docs/workflows.md) and [decision records](docs/decisions/)
- [Candidate acceptance runbook](docs/runbooks/candidate-acceptance.md)

## Contributing

Feedback, bug reports and contributions are welcome. This project is primarily maintained for personal use. Discuss substantial changes in an issue before submitting a pull request. The maintainer decides which changes to accept. Follow the [project workflows](docs/workflows.md).

## Background

The service originally helped name XCOM 2 campaigns. The same readable labels can identify services or other objects independently of attributes that may change later.

## License

The project uses the [GNU Affero General Public License, version 3](LICENSE). The bundled Bottle copy has a separate [MIT license](app/BOTTLE-LICENSE). See the [German data attribution and licence notice](docs/wordlists.md#german-data) for the spelling pairs and their ASCII adaptation.
