"""Constants shared by the API endpoints."""

# Delivery lead time (in days) for a restocking order, keyed by destination warehouse.
# Rule: the lead time depends only on the destination warehouse, reflecting distance
# from the main supplier hub on the US west coast. San Francisco is local (3 days),
# London ships transatlantic (7 days), Tokyo ships transpacific (10 days).
WAREHOUSE_LEAD_TIME_DAYS = {
    "San Francisco": 3,
    "London": 7,
    "Tokyo": 10,
}

# Prefix of a restocking order number, e.g. "RST-2026-0001".
RESTOCKING_ORDER_NUMBER_PREFIX = "RST-"
