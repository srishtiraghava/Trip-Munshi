"""Trip Munshi — a contract-aware dispatcher for small Indian truck operators.

Layer map
---------
``core``         configuration, domain contracts (Pydantic), logging
``api``          HTTP transport: one router per resource, no business logic
``pipeline``     orchestration: one message in -> one PipelineResult out
``channels``     inbound/outbound WhatsApp + speech/photo interpretation (Member A)
``understanding`` message type, language and field extraction (Member A)
``brain``        trip matching, contract maths, drafting, gates (Member B)
``adapters``     external systems: SIE, Claude, SQLite, disk cache, fixtures
"""

__version__ = "0.2.0"

__all__ = ["__version__"]
