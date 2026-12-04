"""Port contract suites (HEX-G1).

Each ``*Contract`` class is an abstract test suite: it defines the
behavioral guarantees a port promises, independent of implementation.
Concrete adapter test classes mix in the contract and provide a
``make_adapter()`` factory — the same suite then certifies every
adapter (Redis, in-memory fakes, future Kafka/RabbitMQ…).
"""
