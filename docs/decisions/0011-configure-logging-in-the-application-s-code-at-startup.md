---
status: accepted
date: 2026-11-21
---

# Configure logging in the application's own code at startup

## Context and Problem Statement

Record [0009](0009-read-the-application-version-from-pyproject.toml.md)
notes that the warning from the version lookup is not visible when the
server runs under uvicorn. Uvicorn's default logging configuration sets
up only its own three loggers (`uvicorn`, `uvicorn.error` and
`uvicorn.access`), and nothing in the project configures the application's
loggers. Later issues depend on visible warnings too: failed downloads,
skipped cards and the list of deleted cards. The application's code also
runs outside uvicorn, in the tests and in the refresh command planned for
a later issue, so the solution has to work there as well. The project
needs one place that decides where the application's log messages go and
which ones are shown.

## Decision Drivers

* Warnings are visible however the code is run: under uvicorn, in tests
  and in the refresh command
* A small scope and few moving parts, in keeping with the project's lean
  approach (see [0005](0005-install-fastapi-bare-with-plain-uvicorn.md))
* Preferring a tool's own ability to a workaround, where the tool covers
  the case
* No setup that depends on remembering a command-line flag (see
  [0007](0007-add-project-root-to-pytest-import-path.md))
* Easy to change later, since the project is not yet an installable
  package
* A call order that a fast test can check, without starting a separate
  Python process

## Considered Options

* Configure logging in the application's own code at startup
* A launcher module that starts uvicorn with a logging configuration
* Pass a logging configuration to uvicorn with `--log-config`
* Log through one of uvicorn's loggers

## Decision Outcome

Chosen option: "configure logging in the application's own code at
startup", because it is the only option that covers every way the code
runs without relying on a launch habit, it adds the least machinery, and
it can be replaced later without much cost.

The setup is one function, `configure_logging`, in its own small module,
so that the refresh command can call it too and it can be tested directly.
Messages go to the terminal (standard error), at warnings and above. Each
line shows the logger name, the level and the message, without a
timestamp. The level is a fixed value held in one named constant and
applied on the `app` logger itself, not on the handler, so that one
setting decides which of the application's messages exist at all. It is
not a `.env` setting for now, because that would add a settings field, an
`.env.example` entry and a test, and a second level control next to
uvicorn's own `--log-level`. Promoting the constant to a setting later is
a one-line change.

The function recognises its own handler by a name, looked up in the `app`
logger's list of handlers, and does nothing if the handler is already
there, so calling it more than once is harmless. Two simpler checks were
rejected. A flag variable can disagree with the logger after a handler is
removed, and checking for any handler at all would skip the setup whenever
another handler, such as a log file added later, was attached first.

`main.py` builds the application in a `create_app()` function. Its first
step is to call `configure_logging`, before `get_version()`, with a
comment saying why the order matters: `get_version()` logs a warning when
`pyproject.toml` cannot be read. A module-level `app = create_app()` keeps
the start command from record
[0005](0005-install-fastapi-bare-with-plain-uvicorn.md),
`uvicorn app.main:app`, unchanged. The function exists so that the order
can be tested by calling it directly, with a stand-in for the version
lookup, instead of starting a separate Python process to import the
module. Uvicorn's `--factory` option, which starts the application from
the function itself, was not used: it would change the start command and
make the start depend on a flag that has to be remembered, the same
weakness as in record
[0007](0007-add-project-root-to-pytest-import-path.md), where the fix
lived in a habit. The setup is called as a function and not triggered by
an import, because the import sorting rule enabled in
[0008](0008-use-ruff-with-a-curated-rule-set.md) is free to reorder
imports.

One variant was set aside as too complex for the project's scope: the
setup could detect that uvicorn has already configured logging and reuse
its handlers, so that the application's messages look like uvicorn's. That
adds a second code path and a dependency on uvicorn applying its
configuration before it imports the application. It can be added later
without undoing this decision.

The preference for a tool's own ability applies here only in part: uvicorn
can configure its own output, but cannot reach the code that runs outside
it. The launcher and `--log-config` options are worth revisiting when the
project becomes an installable package, since a package can also register
short command names.

### Consequences

* Good, because warnings are visible under uvicorn and in tests, and the
  refresh command gets the same behaviour by calling the same function.
* Good, because it needs no new dependency, no new file format and no
  change to how the application is started.
* Good, because the setup function can be tested directly.
* Good, because the order of the setup and the version lookup is guarded
  by a fast test that calls `create_app()` and needs no separate process.
* Good, because `create_app()` calls the setup every time it runs, and a
  repeated call does nothing.
* Good, because changing the level later is a one-line change.
* Bad, because the setup has to run before the first log call, and the
  order depends on the first lines of `create_app()` and a comment. A test
  replaces the version lookup with a stand-in that logs a warning, calls
  `create_app()` and checks that the warning reaches the terminal in the
  handler's format, which guards against the order breaking.
* Bad, because the application's messages do not share uvicorn's format,
  so the terminal shows two styles.
* Bad, because two logging setups side by side can produce duplicated
  lines. A test checks that calling the setup repeatedly attaches only one
  handler.
* Bad, because the application configures logging itself where uvicorn has
  its own mechanism for its own output. This is accepted for now and
  revisited with packaging.
* Bad, because every entry point has to call the setup function, so the
  refresh command must remember to.
* Bad, because the `/health` route is defined inside `create_app()`, and
  will have to move to a router once there are more endpoints.

## Pros and Cons of the Options

### Configure logging in the application's own code at startup

* Good, because it works however the code is run.
* Good, because the setup is code under version control, not a flag to
  remember.
* Good, because it needs no new dependency or file format.
* Good, because the factory lets a test check the call order by calling
  `create_app()` directly.
* Bad, because it must run before the first log call, and the version
  lookup logs a warning when it fails.
* Bad, because it runs when `main.py` is imported, so anything importing
  the application, tests included, gets logging configured.
* Bad, because it has to be kept from clashing with uvicorn's own
  configuration, for example through duplicated lines.

### A launcher module that starts uvicorn with a logging configuration

* Good, because it uses uvicorn's own mechanism, with the configuration in
  code and no flag to remember.
* Bad, because it changes how the application is started. Record 0005
  says the server is started by calling uvicorn directly, and the README
  and later the deployment would change.
* Bad, because a registered command name needs a build system, so without
  packaging the launcher is run as a module with a longer command.
* Bad, because with reload or several workers the call has to sit inside a
  `__main__` guard.
* Bad, because nothing stops someone from running plain
  `uvicorn app.main:app`, which skips the configuration.
* Bad, because the refresh command still needs its own setup.

### Pass a logging configuration to uvicorn with `--log-config`

* Good, because it is the supported way to configure uvicorn's own output.
* Good, because it is declarative, with no ordering to manage in the
  application's code.
* Bad, because it only applies when uvicorn is started with the option, so
  the tests and the refresh command get nothing.
* Bad, because every way of running the application has to carry the
  option, which is the weakness record 0007 rejected for
  `python -m pytest`: the fix lives in a habit.
* Bad, because it needs a configuration file in a format of its own, and a
  file that leaves out `disable_existing_loggers` can silently disable
  loggers created before it, such as the one in `version.py`.

### Log through one of uvicorn's loggers

* Good, because it needs no setup, and the messages appear next to
  uvicorn's own.
* Bad, because it ties the application's code to the server, and
  `version.py` would stop using its own module logger.
* Bad, because it does nothing outside uvicorn, so the tests and the
  refresh command stay silent.
